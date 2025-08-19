import os

ROOT = os.path.dirname(os.path.abspath(__file__))
AIXCC_CRS_SCRATCH_SPACE = os.environ.get("AIXCC_CRS_SCRATCH_SPACE", "/crs_scratch")
STATIC_PATH = f"{AIXCC_CRS_SCRATCH_SPACE}/static"
OUTPUT_PATH = f"{STATIC_PATH}/output"
TOOLS_PATH = f"{STATIC_PATH}/tools"
KLAUS_PATH = f"{TOOLS_PATH}/klaus--"
MY_DIFF_PATH = f"{TOOLS_PATH}/klaus--/llvm_diff/build/my-diff"
COMPILER_WRAPPER_DIR = f"{KLAUS_PATH}/compiler_wrapper"
CODEQL_FILTER_CONFIG = f"{KLAUS_PATH}/codeql_extractor_filter/custom-tracing-config.lua"
LLVM_DIR = f"{TOOLS_PATH}/llvm"
