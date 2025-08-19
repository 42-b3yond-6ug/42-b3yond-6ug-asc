import os

ENV_CONFIGS = {
    "DOCKER_HOST": os.environ.get("DOCKER_HOST", "tcp://dind:2375"),
    "AIXCC_LITELLM_HOSTNAME": os.environ.get("AIXCC_LITELLM_HOSTNAME", "http://litellm"),
    "AIXCC_API_HOSTNAME": os.environ.get("AIXCC_API_HOSTNAME", "http://iapi:8080"),
    "AIXCC_CP_ROOT": os.environ.get("AIXCC_CP_ROOT", "/cp_root"),
    "AIXCC_CRS_SCRATCH_SPACE": os.environ.get("AIXCC_CRS_SCRATCH_SPACE", "/crs_scratch"),
    "LITELLM_KEY": os.environ.get("LITELLM_KEY", "sk-1234"),
    "MYDB_HOST": os.environ.get("MYDB_HOST", "tcp://mydb:3306"),
    "REAL_DOCKER_HOST": os.environ.get("REAL_DOCKER_HOST", os.environ.get("DOCKER_HOST", "tcp://dind:2375")),
}

INPUT_DIR = "/cp/"
PROJECT_ENV_FILE = ".env.project"
DOCKER_ENV_FILE = ".env.docker"

OUTPUT_DIR = "/out/"

RUN_SH_FILE = "run.sh"
GENMUT_DIR_HOST = "/src/tools/genmut/genmut/"
GENMUT_DIR = "/pipeline-tools/genmut/"
JAVAC_PLUGIN_DIR = "/pipeline-tools/javac-plugin/"


DOCKERFILE = f"""FROM {{IMAGE_NAME}}

RUN mkdir -p /pipeline-tools/

# move original jazzer to real_jazzer
COPY ./tools/jazzer-bin/jazzer /classpath/jazzer/real_jazzer
# copy jazzer standalone jar
COPY ./tools/jazzer-bin/jazzer_standalone_deploy.jar /classpath/jazzer/jazzer_standalone_deploy.jar
# copy jazzer script as jazzer
COPY ./tools/jazzer /classpath/jazzer/jazzer
COPY ./tools/jazzer-bin/jazzer-api-project.jar /classpath/jazzer/jazzer-api-project.jar
COPY ./tools/jazzer-bin/libunsafe_provider.jar /classpath/jazzer/libunsafe_provider.jar
# copy genmut dep
COPY ./tools/genmut/ {GENMUT_DIR}
COPY ./tools/antlr-4.8-complete.jar /usr/local/lib/antlr-4.8-complete.jar
# copy javac
COPY ./tools/javac /tmp/javac
# copy mvn
COPY ./tools/mvn /tmp/mvn
# copy javac_plugin
COPY ./tools/javac-plugin/ {JAVAC_PLUGIN_DIR}
# copy build script
COPY ./tools/build.sh /pipeline-tools/build.sh
# copy seeds
COPY seeds /tmp/initial_seeds
# grant permissions
RUN chmod +x /classpath/jazzer/real_jazzer
RUN chmod +x /classpath/jazzer/jazzer
RUN chmod +x /pipeline-tools/build.sh

# run build script
RUN /pipeline-tools/build.sh

"""

