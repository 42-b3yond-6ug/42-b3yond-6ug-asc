##  AIxCC Java Pipeline

### Start

+ Docker Environment Variables

```python
ENV_CONFIGS = {
    # docker host (official dind)
    "DOCKER_HOST": os.environ.get("DOCKER_HOST", "tcp://dind:2375"), 
    # litellm hostname
    "AIXCC_LITELLM_HOSTNAME": os.environ.get("AIXCC_LITELLM_HOSTNAME", "http://litellm"),
    # aixcc api hostname (not required)
    "AIXCC_API_HOSTNAME": os.environ.get("AIXCC_API_HOSTNAME", "http://iapi:8080"),
    # the path of cp root mapped into the docker container / k8s instance
    "AIXCC_CP_ROOT": os.environ.get("AIXCC_CP_ROOT", "/cp_root"),
    # workdir
    "AIXCC_CRS_SCRATCH_SPACE": os.environ.get("AIXCC_CRS_SCRATCH_SPACE", "/crs_scratch"),
    # litellm key
    "LITELLM_KEY": os.environ.get("LITELLM_KEY", "sk-1234"),
    # mysql host
    "MYDB_HOST": os.environ.get("MYDB_HOST", "tcp://mydb:3306"),
    # docker host for unofficial dind
    "REAL_DOCKER_HOST": os.environ.get("REAL_DOCKER_HOST", os.environ.get("DOCKER_HOST", "tcp://dind:2375")),
}
```

+ Mapped Volumes
    - Writable Workdir: `/crs_scratch/:/crs_scratch/`
    - Read Only Sourcedir(cps): `${CP_ROOT}/cp_root/`

### Tools

+ `/tools/genmut`: AI(LLM) based seed generator/mutator.
+ `/tools/javac-plugin`: Javac plugin to include the absolute path of the file on the crash stack trace.
+ `/tools/jazzer-bin`: Customized jazzer, supports code navigation, automatically finds harness, enhanced fuzz guidance, genmut. (https://github.com/TBD-AIxCC/jazzerpro/tree/new/jazzer)
+ `/tools/javac`: Javac wrapper.
+ `/tools/jazzer`: Jazzer wrapper.
+ `/tools/mvn`: MVN wrapper.

