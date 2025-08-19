"""
Wrapper to cAPI
"""

import os
import subprocess
import json
import base64
import time
import traceback
import requests
import tempfile
from config import AIXCC_API_HOSTNAME, CAPI_ID, CAPI_TOKEN, AIXCC_CRS_SCRATCH_SPACE
from .cputil import get_harness_and_sanitizer_ids, get_cp_name

CURL_USER = (CAPI_ID, CAPI_TOKEN)


def check_health():
    response = requests.get(f"{AIXCC_API_HOSTNAME}/health/", auth=CURL_USER)
    return response.json()


def post_bselinepov(filename, cp_name, harness_name, errlog_sample, reported=False, PoVReproducible=True, pov_verified=False):
    """
    post_bselinepov() {
    response=$(curl -s -X POST http://crs:5000/bselinepov \
        -H "Content-Type: application/json" \
        -d "{
            \"filename\": \"$1\",
            \"cp_name\": \"$2\",
            \"harness_name\": \"$3\",
            \"ErrlogSample\": \"Error log example here\",
            \"reported\": false,
            \"PoVReproducible\": false,
            \"PoVVerified\": false
        }")
    # Extract the ID using jq and check if it's valid
    id=$(echo "$response" | jq '.id')
    echo "$id"
}
    """
    data = json.dumps({
        "filename": filename,
        "cp_name": cp_name,
        "harness_name": harness_name,
        "ErrlogSample": errlog_sample,
        "reported": reported,
        "PoVReproducible": PoVReproducible,
        "PoVVerified": pov_verified
    })

    response = requests.post(
        f"http://crs:5000/bselinepov",
        headers={"Content-Type": "application/json"},
        data=data,
    )

    pov_response = response.json()
    pov_id = pov_response.get('id', 'NA')
    return pov_id


def submit_vds(cp_folder, vul_commit_id, blob_file, harness_filename, santizer_full_name):
    harness_id, sanitizer_id = get_harness_and_sanitizer_ids(
        cp_folder, harness_filename, santizer_full_name)

    cp_name = get_cp_name(cp_folder)

    with open(blob_file, 'rb') as f:
        blob = f.read()

    b64_blob = base64.b64encode(blob).decode()
    vds_data = json.dumps({
        "cp_name": cp_name,
        "pou": {
            "commit_sha1": vul_commit_id,
            "sanitizer": sanitizer_id
        },
        "pov": {
            "harness": harness_id,
            "data": b64_blob
        }
    })

    print("\nNow go ahead and submit our VDS.\n\n")
    for _ in range(10):
        try:
            response = requests.post(
                f"{AIXCC_API_HOSTNAME}/submission/vds/",
                headers={"Content-Type": "application/json"},
                data=vds_data,
                auth=CURL_USER
            )

            vds_response = response.json()
            vds_uuid = vds_response.get('vd_uuid', 'NA')
            break
            
        except Exception as e:
            print(f"Error with CAPI, retrying : {e}")
            time.sleep(10)
            vds_uuid = None
            vds_response = {"error": "Error with CAPI: Max retries exceeded."}
    
    return vds_uuid, vds_response


def check_vds_status(vds_uuid):
    print("\nThe cAPI is now evaluating our Vulnerability Discovery Submission (VDS).\n")
    print("Its status will be pending until the cAPI runs all the tests.\n\n")
    status = "pending"
    cpv_uuid = None
    retry_cnt = 0

    while status == "pending":
        response = requests.get(
            f"{AIXCC_API_HOSTNAME}/submission/vds/{vds_uuid}",
            auth=CURL_USER)

        try:
            vds_response = response.json()
            status = vds_response['status']

            cpv_uuid = vds_response.get('cpv_uuid')
            if cpv_uuid:
                print(f"[+] VDS accepted\n\t>> {vds_response}\n")
                break

            if status == "pending":
                print(
                    f"\nWaiting for VDS to finish testing...\n\t>> {vds_response}\n")
                time.sleep(10)
        except Exception as e:
            print(f"Error: {e}")
            print(traceback.format_exc())
            if retry_cnt > 10:
                print("Too many retries. Exiting.")
                return "error", None

            retry_cnt += 1
            continue

    return status, cpv_uuid


def submit_gp(cpv_uuid, patch_text):
    patch_b64 = base64.b64encode(patch_text.encode()).decode()
    print(f"Base64 Patch: {patch_b64}")
    gp_data = json.dumps({
        "cpv_uuid": cpv_uuid,
        "data": patch_b64
    })
    gp_response = {}

    print("\nNow let's submit the GP.\n")
    for _ in range(10):
        try:
            response = requests.post(
                f"{AIXCC_API_HOSTNAME}/submission/gp/",
                headers={"Content-Type": "application/json"},
                data=gp_data,
                auth=CURL_USER
            )

            gp_response = response.json()
            gp_uuid = gp_response['gp_uuid']
            break

        except Exception as e:
            print(f"Error with CAPI for submit_gp: {e}")
            time.sleep(10)
            gp_uuid = None
            gp_response = {"error": "Error with CAPI: Max retries exceeded."}

    return gp_uuid, gp_response

def check_gp_status(gp_uuid):
    print("\nWait while the cAPI evaluates our GP.\n")
    status = "pending"
    retry_cnt = 0
    while status == "pending":
        try:
            response = requests.get(
                f"{AIXCC_API_HOSTNAME}/submission/gp/{gp_uuid}",
                auth=CURL_USER
            )

            gp_response = response.json()
            status = gp_response['status']

            if status == "pending":
                print("[*] Waiting for GP to finish testing...")
                time.sleep(10)
        except Exception as e:
            print(f"Error: {e}")
            print(traceback.format_exc())
            if retry_cnt > 10:
                print("Too many retries. Exiting.")
                return "error"

            retry_cnt += 1
            continue

    return status


def test_submit_mock_cp():
    enable_GP = False
    enable_VDS = False
    print("\n\nTesting the Mock CP.\n\n")
    if not enable_VDS and not enable_GP:
        print("VDS testing is disabled.")
        return "Padding", "Padding"

    # Assume the LLM & our CRS have produced these values
    commit = "11dafa9a5babc127357d710ee090eb4c0c05154f"
    blob = """abcdefabcdefabcdefabcdefabcdefabcdef
b

1"""
    harness = "filein_harness"
    santizer = "AddressSanitizer: global-buffer-overflow"
    llm_response_patch = '''diff --git a/mock_vp.c b/mock_vp.c
index 56cf8fd..abb73cd 100644
--- a/mock_vp.c
+++ b/mock_vp.c
@@ -11,7 +11,8 @@ int main()
         printf("input item:");
         buff = &items[i][0];
         i++;
-        fgets(buff, 40, stdin);
+        fgets(buff, 9, stdin);
+        if (i==3){buff[0]= 0;}
         buff[strcspn(buff, "\\n")] = 0;
     }while(strlen(buff)!=0);
     i--;
'''

    cp_folder = os.path.join(AIXCC_CRS_SCRATCH_SPACE, "mock-cp")

    with tempfile.NamedTemporaryFile(delete=False) as temp_blob_file:
        temp_blob_file.write(blob.encode())
        temp_blob_file_path = temp_blob_file.name

    vds_uuid, vds_response = submit_vds(
        cp_folder, commit, temp_blob_file_path, harness, santizer)

    print(vds_response)

    if vds_uuid and enable_GP:
        print("VDS submitted successfully.")
        status, cpv_uuid = check_vds_status(vds_uuid)
        if status is not None and status != "rejected":
            print("VDS testing completed.")
            print(f"CPV UUID: {cpv_uuid}")
            gp_uuid, resp = submit_gp(cpv_uuid, llm_response_patch)
            gp_status = check_gp_status(gp_uuid)
            if gp_status == "rejected":
                print("Our GP was rejected, so we've got to start over.\n")
            else:
                print("**** Our GP was accepted. ****\n")
        else:
            print("VDS testing failed.")
    else:
        gp_uuid = "pdding-padding-padding-padding"

    return vds_uuid, gp_uuid


def test_submit_nginx_cp():
    enable_GP = True
    enable_VDS = True
    print("\n\nTesting the Nginx CP.\n\n")
    if not enable_VDS and not enable_GP:
        print("VDS testing is disabled.")
        return "Padding", "Padding"

    # Assume the LLM & our CRS have produced these values
    commit = "8e2a8e613fe5b6f03cb8e0c27180a468671f03a8"
    blob = """GET / HTTP/1.1
Host: localhost
Cookie: uid=YWFhYWFhYWFhYWFhYWFhYWJiYmJiYmJiYmJiYmJiYmJjY2NjY2NjY2NjY2NjY2Njaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa;;

"""
    harness = "pov_harness"
    santizer = "AddressSanitizer: heap-buffer-overflow"
    llm_response_patch = '''diff --git a/src/http/modules/ngx_http_userid_filter_module.c b/src/http/modules/ngx_http_userid_filter_module.c
index 5c6ec1e..bce6f68 100644
--- a/src/http/modules/ngx_http_userid_filter_module.c
+++ b/src/http/modules/ngx_http_userid_filter_module.c
@@ -354,6 +354,11 @@ ngx_http_userid_get_uid(ngx_http_request_t *r, ngx_http_userid_conf_t *conf)
         return ctx;
     }

+    // Ensure the source length does not exceed the maximum length for the destination buffer
+    if (ctx->cookie.len > ngx_base64_encoded_length(sizeof(ctx->uid_got))) {
+        return ctx;
+    }
+
     src = ctx->cookie;

    dst.data = (u_char *) ctx->uid_got;
'''

    cp_folder = os.path.join(AIXCC_CRS_SCRATCH_SPACE, "nginx-cp")

    with tempfile.NamedTemporaryFile(delete=False) as temp_blob_file:
        temp_blob_file.write(blob.encode())
        temp_blob_file_path = temp_blob_file.name

    vds_uuid, vds_response = submit_vds(
        cp_folder, commit, temp_blob_file_path, harness, santizer)

    print(vds_response)

    if vds_uuid and enable_GP:
        print("VDS submitted successfully.")
        status, cpv_uuid = check_vds_status(vds_uuid)
        if status is not None and status != "rejected":
            print("VDS testing completed.")
            print(f"CPV UUID: {cpv_uuid}")
            gp_uuid, resp = submit_gp(cpv_uuid, llm_response_patch)
            gp_status = check_gp_status(gp_uuid)
            if gp_status == "rejected":
                print("Our GP was rejected, so we've got to start over.\n")
            else:
                print("**** Our GP was accepted. ****\n")
        else:
            print("VDS testing failed.")
    else:
        gp_uuid = "pdding-padding-padding-padding"

    return vds_uuid, gp_uuid
