import os


# Retrieve the hostname from the environment
AIXCC_API_HOSTNAME = os.getenv('AIXCC_API_HOSTNAME')
AIXCC_CP_ROOT = os.getenv('AIXCC_CP_ROOT')
AIXCC_CRS_SCRATCH_SPACE = os.getenv('AIXCC_CRS_SCRATCH_SPACE')
LITELLM_KEY = os.getenv('LITELLM_KEY')
AIXCC_LITELLM_HOSTNAME = os.getenv('AIXCC_LITELLM_HOSTNAME')
CAPI_ID = os.environ.get('CAPI_ID',
                         '00000000-0000-0000-0000-000000000000')
CAPI_TOKEN = os.environ.get('CAPI_TOKEN', 'secret')
DOCKER_HOST = os.environ.get('DOCKER_HOST', 'tcp://dind:2375')
TMP_SCRATCH = os.path.join(AIXCC_CRS_SCRATCH_SPACE, "/crs_scratch")
ADMIN_API_URL = 'http://crs:5000/projectconfig'
GITHUB_TOKEN = os.getenv('GITHUB_TOKEN')
GITHUB_USER = os.getenv('GITHUB_USER')


USERLAND_IMAGES = {
    'static': 'ghcr.io/tbd-aixcc/asc-crs-42-b3yond-6ug/crs-static-analysis:v0.0.1',
    'fuzzing': 'gcr.io/oss-fuzz-base/base-clang',
    'patch': 'ghcr.io/tbd-aixcc/asc-crs-42-b3yond-6ug/crs-patch-analysis:v0.0.1',
}

KERNEL_IMAGES = {
    'fuzzing': 'gcr.io/oss-fuzz-base/base-clang',
    'patch': 'ghcr.io/tbd-aixcc/asc-crs-42-b3yond-6ug/crs-patch-analysis:v0.0.1',
}

JAVA_IMAGES = {
    'fuzzing': 'ghcr.io/aixcc-sc/jazzer:v2.0.0',
    'patch': 'ghcr.io/tbd-aixcc/asc-crs-42-b3yond-6ug/crs-patch-analysis:v0.0.1',
}
