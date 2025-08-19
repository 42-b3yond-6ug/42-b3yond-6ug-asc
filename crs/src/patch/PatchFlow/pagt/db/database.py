import json
import os
import copy
from functools import wraps
from sqlalchemy import asc, create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import NullPool
from typing import Any, Dict, List, Optional, Callable, Tuple

from pagt.verifier.results import SecTestResult
from pagt.db.entry import Base, PAGTPoV, PAGTPoVGroup, PAGTPatch, PAGTRepair, VDS
from pagt.verifier import Verifier
from pagt.utils import create_crs_scratch_tmp_file, md5, PROC_MANAGER, get_crs_scratch_space
from pagt.sanitizer import Sanitizer
from pagt.logger import log


DATABASE_LOCK = PROC_MANAGER.Lock()


def synchronized(func: Callable[..., Any]) -> Callable[..., Any]:
    @wraps(func)
    def wrapper(*args: Any, **kwargs: Any) -> Any:
        log.info(f"Acquiring database lock for {func.__name__}")
        with DATABASE_LOCK:
            log.info(f"Acquired database lock for {func.__name__}")
            return func(*args, **kwargs)

    return wrapper


class Database:
    ENGINE = None

    def __init__(self, url: str) -> None:
        self.url: str = url
        assert Database.ENGINE is None
        Database.ENGINE = create_engine(url, poolclass=NullPool)
        Base.metadata.create_all(Database.ENGINE)

    @property
    def _Session(self) -> sessionmaker:
        return sessionmaker(bind=Database.ENGINE)

    @synchronized
    def upstream_sync(self, verifier: Verifier) -> None:
        log.info("Starting upstream sync")
        with self._Session() as session:
            # Query for all VDS entries with status 0 that are not in PAGTPoV table
            vds_entries = (
                session.query(VDS)
                .filter(
                    VDS.status == 0,
                    VDS.id.notin_(session.query(PAGTPoV.vds_id).distinct()),
                )
                .all()
            )

            for vds in vds_entries:
                # Perform a security test on the VDS entry
                result, report = verifier.security_test(
                    vds.filename,
                    vds.harness_name,
                    vds.sanitizer_name,
                )

                # If the security test did not detect an issue, log an error and continue to the next entry
                if result != SecTestResult.DETECTED:
                    log.error(f"Failed to verify the PoV {vds.filename}")
                    continue

                # Try to find an existing PAGTPoVGroup matching the report details
                group = None
                if (
                    g := (
                        session.query(PAGTPoVGroup)
                        .filter_by(
                            cwe=report.cwe,
                            commit=vds.commit_id,
                            report_md5=md5(report.summary),
                        )
                        .first()
                    )
                ) is not None:
                    group = g
                    group.size += 1
                else:
                    group = PAGTPoVGroup(
                        cwe=report.cwe,
                        commit=vds.commit_id,
                        report_md5=md5(report.summary),
                        size=1,
                        select_count=0,
                    )
                    session.add(group)

                session.commit()

                pov = PAGTPoV(
                    path=vds.filename,
                    sanitizer=vds.sanitizer_name,
                    commit=vds.commit_id,
                    harness=vds.harness_name,
                    report=report.content,
                    group_id=group.id,
                    select_count=0,
                    patched=False,
                    vds_id=vds.id,
                )

                patched = False
                session.add(pov)
                session.commit()

                # Check if any PAGTPatch can successfully patch the VDS entry
                for pagt_patch in session.query(PAGTPatch).all():
                    tmp_file = create_crs_scratch_tmp_file()
                    with open(tmp_file, "w") as f:
                        f.write(pagt_patch.diff)

                    # Perform the security test with the patch applied
                    if verifier.security_test(
                        vds.filename,
                        vds.harness_name,
                        Sanitizer.AIxCC,
                        tmp_file,
                        pagt_patch.source,
                        cache=True,
                    ):
                        patched = True
                        session.add(PAGTRepair(pov_id=pov.id, patch_id=pagt_patch.id))

                if patched:
                    pov.patched = True
                    group.size -= 1
                session.commit()

    @synchronized
    def select_pov(self) -> Optional[Tuple[PAGTPoV, str]]:
        log.info("Selecting PoV...")
        with self._Session() as session:
            selected_group: PAGTPoVGroup = (
                session.query(PAGTPoVGroup)
                .filter(PAGTPoVGroup.size != 0)
                .order_by(
                    asc(PAGTPoVGroup.select_count),
                    asc(PAGTPoVGroup.cwe),
                )
                .limit(1)
                .one_or_none()
            )
            if selected_group is None:
                return None

            selected_pov: PAGTPoV = (
                session.query(PAGTPoV)
                .filter_by(
                    group_id=selected_group.id,
                    patched=False,
                )
                .order_by(asc(PAGTPoV.select_count))
                .limit(1)
                .one_or_none()
            )
            if selected_pov is None:
                return None

            selected_pov.select_count += 1
            selected_group.select_count += 1

            session.commit()
            ctx_path = os.path.join(get_crs_scratch_space(), "patch/contexts", f"{selected_pov.id}.json")
            if os.path.exists(ctx_path):
                with open(ctx_path, "r") as f:
                    data = f.read()
            else:
                data = "[]"
            return copy.copy(selected_pov), data

    @synchronized
    def update_pov(self, pov_id: int, new_ctx_data: List[Dict[str, Any]], patched: bool) -> None:
        ctx_path = os.path.join(get_crs_scratch_space(), "patch/contexts", f"{pov_id}.json")
        try:
            with open(ctx_path, "r") as f:
                ctx_data = json.loads(f.read())
            ctx_data.extend(new_ctx_data)
        except:
            ctx_data = new_ctx_data

        with open(ctx_path, "w") as f:
            f.write(json.dumps(ctx_data))

        with self._Session() as session:
            pov: PAGTPoV = session.query(PAGTPoV).filter_by(id=pov_id).first()

            if patched and pov.patched is False:
                pov.patched = True
                group: PAGTPoVGroup = session.query(PAGTPoVGroup).filter_by(id=pov.group_id).first()
                assert group is not None

                group.size -= 1

            session.commit()

    @synchronized
    def insert_patch(self, patch_diff: str, patch_source: str, verifier: Verifier) -> None:
        log.info(f"Inserting patch... (patch_source: {patch_source}, patch_diff: {patch_diff})")
        with self._Session() as session:
            patch = PAGTPatch(diff=patch_diff, source=patch_source)
            session.add(patch)
            session.commit()
            patch_id = patch.id

        patch_file = create_crs_scratch_tmp_file()
        with open(patch_file, "w") as f:
            f.write(patch_diff)

        with self._Session() as session:
            for pov in session.query(PAGTPoV).all():
                if verifier.security_test(
                    pov.path,
                    pov.harness,
                    Sanitizer.AIxCC,
                    patch_file,
                    patch_source,
                    cache=True,
                ):
                    repair = PAGTRepair(pov_id=pov.id, patch_id=patch_id)
                    session.add(repair)
                    if pov.patched == False:
                        pov.patched = True
                        group = session.query(PAGTPoVGroup).filter_by(id=pov.group_id).first()
                        group.size -= 1

            session.commit()

    # NOTE: deprecated method
    # @synchronized
    # def remove_patch(self, patch_id: int) -> None:
    #     with self._Session() as session:
    #         patch = session.query(PAGTPatch).filter_by(id=patch_id).first()
    #         if patch is None:
    #             return

    #         repairs = session.query(PAGTRepair).filter_by(patch_id=patch_id)
    #         for repair in repairs:
    #             if session.query(PAGTRepair).filter((PAGTRepair.pov_id == repair.pov_id) & (PAGTRepair.patch_id != patch_id)).count() == 0:
    #                 pov = session.query(PAGTPoV).filter_by(id=repair.pov_id).first()
    #                 pov.patched = False
    #                 group = session.query(PAGTPoVGroup).filter_by(id=pov.group_id).first()
    #                 group.size += 1

    #         session.delete(patch)
    #         session.delete(repairs)
    #         session.commit()
