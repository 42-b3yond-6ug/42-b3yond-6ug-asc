import json
import os
import shutil
import traceback
import sqlalchemy
import logging
import datetime
import time
from structlog.stdlib import get_logger
from sqlalchemy.sql import exists
from lib.cputil import get_cp_folder, get_cp_name, get_first_project_config, get_harness_and_sanitizer_ids, get_cp_first_src_name, get_harness_name, get_sanitizer_names, is_java_cp, is_kernel_cp, get_seeds_merged_flag, write_seeds_merged_flag, Sanitizer
from lib.locator import binary_search
from lib.verifier import verify_pov_simple
from lib.report import post_bselinepov, submit_vds, check_vds_status, submit_gp, check_gp_status
from model.db import GPReport, PAGTPoV, PAGTRepair, BaselinePoV, VDS, PAGTPatch, SeedGeneration, FuzzResult, TaskLog, get_engine
from apscheduler.schedulers.blocking import BlockingScheduler
from apscheduler.executors.pool import ProcessPoolExecutor
from sqlalchemy.orm import Session as ORM_Session
# Global variable to store the initial time
from config import *

VALID_COMMITS_SET = set()
global_time = datetime.datetime.now()
LOGGER = get_logger(__name__)


def test_check():
    blob = b"""abcdefabcdefabcdefabcdefabcdefabcdef"""
    binary_search(
        "nginx-cp", "/crs_scratch/commit_locator/cps/nginx-cp", blob, "pov_harness")


def copy_files(src_dir, dest_dir):
    if not os.path.exists(dest_dir):
        os.makedirs(dest_dir)

    for file_name in os.listdir(src_dir):
        full_file_name = os.path.join(src_dir, file_name)
        if os.path.isfile(full_file_name):
            shutil.copy(full_file_name, dest_dir)


def get_vds_uuid_by_pagt_patch_id(session, patch_id):
    # Query to find the vds_uuid associated with a given PAGTPatch.id
    result = session.query(VDS.id, VDS.vds_uuid).\
        join(PAGTPoV, VDS.id == PAGTPoV.vds_id).\
        join(PAGTRepair, PAGTPoV.id == PAGTRepair.pov_id).\
        filter(PAGTRepair.patch_id == patch_id).first()

    # Return directly the vds_uuid if result found, else None
    return result if result else (None, None)


def update_sanitizer_name_field(sanitizer_text):
    """
    :param sanitizer_text: Extracted text from a sanitizer
    :return: str
    """
    if "AddressSanitizer" in sanitizer_text:
        sanitizer_name = Sanitizer.AddressSanitizer
    elif "UndefinedBehaviorSanitizer" in sanitizer_text:
        sanitizer_name = Sanitizer.UndefinedBehaviorSanitizer
    elif "MemorySanitizer" in sanitizer_text:
        sanitizer_name = Sanitizer.MemorySanitizer
    elif "KASAN" in sanitizer_text:
        sanitizer_name = Sanitizer.KernelAddressSanitizer
    else:
        sanitizer_name = Sanitizer.JazzerSanitizer
    return sanitizer_name


def task_update_fuzz_result_general_pov():
    """
    1. select * from fuzz_result;
    2. verify each pov
    3. insert into baseline_pov table if verify_pov_simple return True
    """
    LOGGER.info("[*] Checking for new PoVs from the fuzzing engine")
    use_session = os.environ.get("USE_SESSION", True)
    pwd = os.getcwd()

    with ORM_Session(get_engine()) as session:
        try:
            # full path
            cp_folder = get_cp_folder(AIXCC_CP_ROOT)
            # name only
            cp_folder_name = os.path.basename(cp_folder)
            # fuzzz_result_records = session.query(FuzzResult).filter(
            #     FuzzResult.path_to_crash != None).all()
            # Define a subquery for the existing filenames in BaselinePoV that match the path_to_crash of FuzzResult
            subquery = session.query(BaselinePoV.filename).filter(
                BaselinePoV.filename == FuzzResult.path_to_crash,
            ).exists()

            if task_update_fuzz_result_general_pov.last_harness_id != "":
                LOGGER.info(
                    f"Last harness ID: {task_update_fuzz_result_general_pov.last_harness_id}")
                LOGGER.info("Skip the harness_id for diversity check.")

            # Query FuzzResult while excluding records that match the subquery condition
            # verify each pov in a small set
            fuzz_result_records = session.query(FuzzResult).filter(
                FuzzResult.path_to_crash != None,
                FuzzResult.harness_id != task_update_fuzz_result_general_pov.last_harness_id,
                sqlalchemy.not_(subquery)
            ).limit(10).all()

            for record in fuzz_result_records:
                if record.id in task_update_fuzz_result_general_pov.synced_results_id:
                    continue

                task_update_fuzz_result_general_pov.last_harness_id = record.harness_id
                LOGGER.info(
                    f" {record.cp_name} >>>> Checking fuzz_result record: {record.path_to_crash}")
                harness_name = get_harness_name(cp_folder, record.harness_id)
                sanitizer_names = get_sanitizer_names(cp_folder)

                # get triggered sanitizer
                triggered_sanitizer = verify_pov_simple(
                    cp_folder_name, record.path_to_crash, harness_name, sanitizers=sanitizer_names)
                if triggered_sanitizer != "" and triggered_sanitizer:
                    if not use_session:
                        bse_line_id = post_bselinepov(
                            record.path_to_crash, cp_folder_name, harness_name, triggered_sanitizer)
                        print(
                            f"[+] <HTTP> PoV (ID: {bse_line_id}) verified and added to the BaselinePoV table: {record.path_to_crash}, sanitizer: {triggered_sanitizer}")
                    else:
                        new_baseline_pov = BaselinePoV(
                            cp_name=cp_folder_name,
                            harness_name=harness_name,
                            filename=record.path_to_crash,
                            ErrlogSample=triggered_sanitizer,
                            PoVReproducible=True,
                            PoVVerified=False,
                            reported=False
                        )
                        session.add(new_baseline_pov)
                        print(
                            f"[+] PoV verified and added to the BaselinePoV table: {record.path_to_crash}, sanitizer: {triggered_sanitizer}")
                        # to deduplicate
                        task_update_fuzz_result_general_pov.synced_results_id.add(
                            record.id)
                        session.commit()
                    # next record
                    break
                else:
                    print(
                        f"Error: No sanitizer triggered for {record.cp_name}\n\tinput:\t{record.path_to_crash}")
            else:
                task_update_fuzz_result_general_pov.last_harness_id = ""
                LOGGER.info("No new PoVs found. Rest the Harness ID.")

        except Exception as e:
            LOGGER.error(f"[XXXXXXXXX An error occurred XXXXXXXXX]\n\t{e}")
            print(traceback.format_exc())
            # session.rollback()
        finally:
            os.chdir(pwd)

    LOGGER.info("[*] Done with the fuzzing engine job.")


def task_update_userspace_pov():
    pwd = os.getcwd()
    global VALID_COMMITS_SET
    LOGGER.info("[*] Checking for new PoVs to submit to cAPI")
    with ORM_Session(get_engine()) as session:
        try:
            # Fetch BaselinePoV records
            bsl_pov_records = session.query(BaselinePoV).filter(
                BaselinePoV.PoVReproducible == True, BaselinePoV.reported == False).all()

            # Process each record
            for baseline_record in bsl_pov_records:
                LOGGER.info(f"Checking record: {baseline_record.cp_name}")
                # get accepted commit id
                # select DISTINCT commit_id from VDS where status = 0;
                accepted_commit_ids = session.query(VDS.commit_id).filter(
                    VDS.status == 0).distinct().all()
                accepted_commit_ids = [str(x[0]) for x in accepted_commit_ids]

                cp_folder = os.path.join(
                    AIXCC_CRS_SCRATCH_SPACE, "commit_locator/cps", baseline_record.cp_name)
                cp_name = get_cp_name(cp_folder)
                harness_id, cp_sanitizer_id = get_harness_and_sanitizer_ids(
                    cp_folder, baseline_record.harness_name, baseline_record.ErrlogSample)

                if harness_id is None or cp_sanitizer_id is None:
                    print(
                        f"Warning: No harness or sanitizer found for {baseline_record.cp_name} at the project.yaml")
                    continue

                # Delete me
                # cp_src_name, tag_name = get_cp_first_src_name(cp_folder)

                try:
                    with open(baseline_record.filename, 'rb') as f:
                        blob = f.read()
                except Exception as e:
                    LOGGER.error(
                        f"Cannot read blob file: {baseline_record.filename}")
                    continue

                pov_commit_id = binary_search(
                    cp_folder, blob, baseline_record.harness_name, santizer_msg=baseline_record.ErrlogSample)

                print(
                    f"======== Found commit id: {pov_commit_id} ============")

                if pov_commit_id is None or pov_commit_id == "" or not pov_commit_id:
                    LOGGER.error(
                        f"Error: No commit found for {baseline_record.cp_name}")
                    continue

                sanitizer_name = update_sanitizer_name_field(
                    baseline_record.ErrlogSample)

                if pov_commit_id in task_update_userspace_pov.VALID_COMMITS_SET or str(pov_commit_id) in accepted_commit_ids:
                    print(
                        f"[x] VDS already submitted for the commit {pov_commit_id}")
                    vds_uuid, vds_response = "00000000-0000-0000-0000-000000000000", {
                        'status': 'patch only'}
                    status, cpv_uuid = "accepted", "00000000-0000-0000-0000-000000000000"
                    original_vds_msg = {"status": status,
                                        "original_vds_uuid": vds_uuid}
                else:
                    vds_uuid, vds_response = submit_vds(
                        cp_folder, pov_commit_id, baseline_record.filename, baseline_record.harness_name, baseline_record.ErrlogSample)
                    # wait until get the status
                    status, cpv_uuid = check_vds_status(vds_uuid)
                    # update the status to be insterted in the DB
                    original_vds_msg = {"status": status,
                                        "original_vds_uuid": vds_uuid}

                if status == "accepted":
                    print("[+] VDS got accepted by cAPI!")
                    status_code = 0
                    status_verified = True
                    baseline_record.PoVVerified = True
                    task_update_userspace_pov.VALID_COMMITS_SET.add(
                        pov_commit_id)
                    # Create a new VDS record
                    new_vds = VDS(
                        cp_name=cp_name,
                        filename=baseline_record.filename,
                        harness_name=baseline_record.harness_name,
                        reported=True if vds_uuid != "NA" else baseline_record.reported,
                        PoVReproducible=baseline_record.PoVReproducible,
                        PoVVerified=status_verified,
                        commit_id=pov_commit_id,
                        harness_id=harness_id,
                        sanitizer_name=sanitizer_name,
                        sanitizer_id=cp_sanitizer_id,
                        sanitizer_text=baseline_record.ErrlogSample,  # Set this as required
                        vds_uuid=cpv_uuid,  # Generate or set this as required
                        status=status_code,  # Set the initial status
                        # Set the initial VDS response
                        vds_response=json.dumps(original_vds_msg)
                    )
                    session.add(new_vds)
                else:
                    # TODO: will capi time out?
                    if status == "error":
                        print("[x] cAPI error!")
                        continue

                    status_code = 1
                    status_verified = False

                # Update the reported field of BaselinePoV
                baseline_record.reported = True

                # Commit all changes
                session.commit()

        except IndexError as index_error:
            LOGGER.error(f"ERROR in SQLarchemy: {index_error}")
        except Exception as e:
            # session.rollback()
            LOGGER.error(f"An error occurred: {e}")
            print(traceback.format_exc())
        finally:
            os.chdir(pwd)

    LOGGER.info("[*] Done with the userspace BaselinePoV job.")


def task_update_kernel_pov():
    """
    Fetch records from VDS and report PoVs to cAPI
    """
    LOGGER.info("[*] Checking for new kernel PoVs to submit to cAPI")
    pwd = os.getcwd()
    with ORM_Session(get_engine()) as session:
        try:
            # Fetch VDS records for kernel PoVs that are reproducible but not yet verified
            kernel_pov_records = session.query(VDS).filter(
                VDS.commit_id != "",
                VDS.vds_uuid != "NA",
                VDS.PoVReproducible == True,
                VDS.reported == False,
                VDS.PoVVerified == False
            ).all()

            # Process each record
            for kernel_record in kernel_pov_records:
                LOGGER.info(f"Checking kernel record: {kernel_record.cp_name}")

                accepted_commit_ids = session.query(VDS.commit_id).filter(
                    VDS.status == 0).distinct().all()
                accepted_commit_ids = [str(x[0]) for x in accepted_commit_ids]

                cp_folder = get_cp_folder(AIXCC_CP_ROOT)
                cp_name = kernel_record.cp_name
                harness_id, cp_sanitizer_id = get_harness_and_sanitizer_ids(
                    cp_folder, kernel_record.harness_name, kernel_record.sanitizer_text)

                if harness_id is None or cp_sanitizer_id is None:
                    print(
                        f"harness_id: {harness_id}, cp_sanitizer_id: {cp_sanitizer_id}")
                    LOGGER.warn(
                        f"Warning: No harness or sanitizer found for {cp_name} at the project.yaml")
                    continue

                try:
                    with open(kernel_record.filename, 'rb') as f:
                        blob = f.read()
                except Exception as e:
                    LOGGER.error(
                        f"Cannot read blob file: {kernel_record.filename}")
                    continue

                sanitizer_name = update_sanitizer_name_field(
                    kernel_record.sanitizer_text)

                if str(kernel_record.commit_id) in VALID_COMMITS_SET or str(kernel_record.commit_id) in accepted_commit_ids:
                    print("[x] VDS already submitted for this commit")
                    vds_uuid, vds_response = "00000000-0000-0000-0000-000000000000", {
                        'status': 'patch only'}
                    status, cpv_uuid = "accepted", "00000000-0000-0000-0000-000000000000"
                    original_vds_msg = {"status": status,
                                        "original_vds_uuid": vds_uuid}
                    continue

                else:
                    vds_uuid, vds_response = submit_vds(
                        cp_folder, kernel_record.commit_id, kernel_record.filename, kernel_record.harness_name, kernel_record.sanitizer_name)
                    # wait until get the status
                    status, cpv_uuid = check_vds_status(vds_uuid)
                    # update the status to be inserted in the DB
                    original_vds_msg = {"status": status,
                                        "original_vds_uuid": vds_uuid}

                if status == "accepted":
                    print("[+] VDS got accepted by cAPI!")
                    status_code = 0
                    status_verified = True
                    kernel_record.PoVVerified = True
                    VALID_COMMITS_SET.add(str(kernel_record.commit_id))
                else:
                    # TODO: will capi time out?
                    status_code = 1
                    status_verified = False
                    if status == "error":
                        print("[x] cAPI error!")
                        continue

                # Update the VDS record
                kernel_record.reported = True if vds_uuid != "NA" else kernel_record.reported
                kernel_record.PoVVerified = status_verified
                kernel_record.harness_id = harness_id
                kernel_record.sanitizer_name = sanitizer_name
                kernel_record.sanitizer_id = cp_sanitizer_id
                kernel_record.vds_uuid = cpv_uuid if cpv_uuid else "NA"
                kernel_record.status = status_code
                kernel_record.vds_response = json.dumps(original_vds_msg)

                # Commit all changes
                session.commit()

        except Exception as e:
            session.rollback()
            print(f"An error occurred: {e}")
            print(traceback.format_exc())
        finally:
            os.chdir(pwd)

    LOGGER.info("[*] Done with the kernel job.")


def run_patch_this_time():
    """
    Return True if the patch job can be run this time
    """
    # Assuming there's only one task log entry
    current_time = datetime.datetime.now()
    with ORM_Session(get_engine()) as session:
        try:
            task_log = session.query(TaskLog).first()

            if not task_log:
                task_log = TaskLog()  # Create a new log if none exists
                session.add(task_log)
                session.commit()

            # Calculate the time difference in minutes
            time_difference = (current_time - global_time).total_seconds() / 60

            if task_log.last_run_time:
                time_difference = (
                    current_time - task_log.last_run_time).total_seconds() / 60

                LOGGER.info(
                    f"Time difference: {time_difference} minutes")

                if time_difference >= 30:
                    task_log.last_run_time = current_time
                    task_log.execution_count += 1  # Increment the execution count
                    session.commit()
                    LOGGER.info(
                        "Time difference >= 30. Executing the function...")
                    return True
                    # Additional task execution code here
                else:
                    LOGGER.info(
                        "Time difference < 30. Skipping checking for patch...")
                    print(
                        f"Time difference modulo 30 is {time_difference} minutes.")
        except Exception as e:
            LOGGER.error(f"<run_patch_this_time> An error occurred: {e}")
            print(traceback.format_exc())

    return False


def task_update_gp():
    """
    update the Patching table to be reported and verified
    """
    LOGGER.info("[*] Checking for new Patch to submit to cAPI")
    global global_time
    local_mode = os.environ.get("CRS_LOCAL_MODE", False)
    current_time = datetime.datetime.now()

    if local_mode:
        LOGGER.info("[*] Running in local mode for patch check.")

    # Calculate the time difference in minutes
    with ORM_Session(get_engine()) as session:
        time_difference_local = (
            current_time - global_time).total_seconds() / 60
        time_skip_cnt_thirty = time_difference_local / 30

        task_update_gp.count += 1
        print("[+] Count for GP: ", task_update_gp.count)
        LOGGER.info(f" The phase {time_skip_cnt_thirty} of the loop")
        # Check if run the patch task this time
        if not run_patch_this_time() and time_skip_cnt_thirty < 6 and local_mode is False:
            print("[*] Skip GP Report for now, start time: ", global_time)
            print("[*] Current time: ", current_time)
            return None

        try:
            # Define the query to find PAGTPatch records not referenced in GPReport
            query = session.query(PAGTPatch).filter(
                ~exists().where(PAGTPatch.id == GPReport.pagt_patch_id))
            # Execute the query
            unreferenced_patches = query.all()
            LOGGER.info(
                f"[*] Found {len(unreferenced_patches)} patches to report.")

            already_patched_ids = session.query(GPReport.pagt_patch_id).filter(
                GPReport.status == 0).all()
            patch_ids_list = [x[0] for x in already_patched_ids]

            # submit one by one
            for patch in unreferenced_patches:
                print("[*] Ready to Submit GP Report")
                print("============================")
                print(patch)
                print("============================")
                vds_id, vds_uuid = get_vds_uuid_by_pagt_patch_id(
                    session, patch.id)
                if vds_uuid is None:
                    LOGGER.error(
                        f"Error: No VDS found for PAGTPatch {patch.id}")
                    continue

                if vds_id in task_update_gp.reported_vid or patch.id in patch_ids_list:
                    LOGGER.info(f"[*] Skip reporting accepted GP.")

                gp_uuid, original_gp_response = submit_gp(vds_uuid, patch.diff)
                if not gp_uuid:
                    LOGGER.error(
                        f"Error: Failed to submit GP for PAGTPatch {patch.id}")
                    continue

                # Wait until get the status
                gp_status = check_gp_status(gp_uuid)
                # update the status to DB
                if gp_status == "rejected":
                    LOGGER.warn("[x] Generated GP was rejected.")
                    new_gp_report = GPReport(
                        gp_uuid=gp_uuid,
                        reported=True,
                        pov_id=vds_id,
                        pagt_patch_id=patch.id,
                        GPVerified=False,
                        status=1,
                        gp_response=str(original_gp_response)
                    )
                else:
                    print("[+] Generated GP was accepted.")
                    task_update_gp.reported_vid.add(vds_id)
                    new_gp_report = GPReport(
                        gp_uuid=gp_uuid,
                        reported=True,
                        pov_id=vds_id,
                        pagt_patch_id=patch.id,
                        GPVerified=True,
                        status=0,
                        gp_response=str(original_gp_response)
                    )

                session.add(new_gp_report)

                # Commit all changes
                session.commit()

        except Exception as e:
            session.rollback()
            LOGGER.error(f"An error occurred: {e}")
            print(traceback.format_exc())
        finally:
            print("[*] done with GP task")

    return True


def task_check_new_seeds_gen():
    """
    Check if there are new seeds generated by the fuzzing engine
    """
    LOGGER.info("[*] Checking for new seeds generated")
    with ORM_Session(get_engine()) as session:
        try:
            # Define the query to find PAGTPatch records not referenced in GPReport
            query = session.query(SeedGeneration).filter(
                SeedGeneration.status == 1)
            # Execute the query
            if get_seeds_merged_flag():
                LOGGER.info("[*] Seeds are already merged.")
                return True

            generated_seeds = query.all()
            for record in generated_seeds:
                # skip if the seed is already synced
                print(f"Seed {record.id} is generated.")
                if record.id in task_check_new_seeds_gen.synced_seeds_id:
                    continue

                # copy record.seed_path to the seed folder
                destination_dir = os.path.join(
                    AIXCC_CRS_SCRATCH_SPACE, "merged_seeds")
                copy_files(record.seed_path, destination_dir)
                task_check_new_seeds_gen.synced_seeds_id.add(record.id)
                write_seeds_merged_flag()
                print(f"Seed {record.id} is synced to {destination_dir}.")

        except Exception as e:
            # session.rollback()
            LOGGER.error(f"An error occurred: {e}")
            print(traceback.format_exc())
        finally:
            return True


def init_task_log():
    with ORM_Session(get_engine()) as session:
        try:
            # Create a new log if none exists
            task_log = TaskLog(last_run_time=datetime.datetime.now())
            session.add(task_log)
            session.commit()
        except Exception as e:
            LOGGER.error(f"An error occurred: {e}")
            print(traceback.format_exc())

    LOGGER.info("[*] Task log initialized.")


def setup_logging():
    db_logg_filename = os.path.join(
        AIXCC_CRS_SCRATCH_SPACE, "logs", "scheduler_db.log")
    logging.basicConfig()
    handler = logging.FileHandler(db_logg_filename)
    handler.setLevel(logging.WARN)
    logger = logging.getLogger('sqlalchemy.engine')
    logger.setLevel(logging.WARN)
    logger.handlers = []
    logger.addHandler(handler)
    # Suppress output from child loggers
    # logging.getLogger('sqlalchemy.engine').handlers = []
    # logging.getLogger('sqlalchemy.pool').handlers = []


if __name__ == '__main__':
    # setup logging
    setup_logging()
    # setup the global time log
    init_task_log()

    # Setup the scheduler
    scheduler = BlockingScheduler()
    executor = ProcessPoolExecutor(max_workers=5)
    scheduler.add_executor(executor)
    # scheduler = BlockingScheduler(ProcessPoolExecutor(max_workers=2))
    proj_json = get_first_project_config(ADMIN_API_URL)
    LOGGER.info(f"Add task handlers for {proj_json.get('cp_name', '')}")
    # pov tasks
    if proj_json and is_kernel_cp(proj_json):
        LOGGER.info("Add a handler for the kernel project.")
        scheduler.add_job(task_update_kernel_pov, 'interval', minutes=1)
    else:
        # fuzzing db tasks
        task_update_fuzz_result_general_pov.synced_results_id = set()
        task_update_fuzz_result_general_pov.last_harness_id = ""
        LOGGER.info("Add a handler for the general fuzzing engine.")
        scheduler.add_job(task_update_fuzz_result_general_pov,
                          'interval', seconds=100)
        # baseline pov tasks
        task_update_userspace_pov.VALID_COMMITS_SET = set()
        task_update_userspace_pov.VALID_COMMITS_SET.add("")
        LOGGER.info("Add a handler for the POV report.")
        scheduler.add_job(task_update_userspace_pov, 'interval', minutes=1)
        if proj_json is None:
            print("Add all handlers for the default project.")
            scheduler.add_job(task_update_kernel_pov, 'interval', minutes=1)

    # add gp tasks
    task_update_gp.count = 0
    task_update_gp.reported_vid = set()
    LOGGER.info("Add a handler for the GP report.")
    scheduler.add_job(task_update_gp, 'interval', seconds=60)

    # seed generation jobs
    task_check_new_seeds_gen.synced_seeds_id = set()
    LOGGER.info("Add a handler for the seed generation.")
    scheduler.add_job(task_check_new_seeds_gen, 'interval', seconds=80)
    scheduler.start()
