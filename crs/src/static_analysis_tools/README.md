# Static Analysis Tools Documentation

## Building and Compiling

### Building Source Code

To compile the source code, follow these steps:

1. **Trigger GitHub Actions**:
   - Navigate to your repository on GitHub and find the `Static Analysis Tools Build` Actions.
   - Manually trigger the GitHub Actions workflow responsible for compilation and select Job: `build_llvm`, `build_klaus`, `build_kint`.
   - Upon completion, the output files will be placed under the `BINARY` branch of the repository. The expected folders include `llvm`, `kint`, and `klaus`.

> Note: Compiling requires using both Ubuntu 20.04 and Ubuntu 22.04 versions along with numerous compilation dependencies. Using GitHub Actions for compilation is the simplest method. You can also find the compilation commands in `.github/workflows/build_binary.yml` to perform manual compilation if desired.



### Building the Docker Image

To compile the Docker image, execute the following steps:

1. **Prerequisites**:

   - Ensure you have Docker installed. You can download Docker from [Docker's official website](https://www.docker.com/get-started).
   - Ensure you have sufficient permissions to run Docker commands (usually requires `sudo`).

2. **Clone the Repository**:

   ```bash
   git clone https://github.com/TBD-AIxCC/static_analysis_tools
   cd static-analysis-tools
   ```

3. **Build the Docker Image**:

   - Run the build script provided in the repository:

   ```bash
   sudo ./build.sh
   ```

   - This script will create a Docker image with all the necessary dependencies and tools required for static analysis.

4. **Verify the Docker Image**:

   - After the build completes, verify the Docker image is created by listing your Docker images:

   ```bash
   sudo docker images
   ```

   - You should see an image named `static-analysis-tools` in the list.



## Running Static Analysis

To start the static analysis, follow these steps:

1. **Start Docker Compose**:

   - Run the following command to start the analysis:

   ```bash
   docker compose up
   ```

2. **Automatic Analysis**:

   - Once started, the system will automatically read all folders under `cp_root` and perform the analysis. The results will be output to the database in the `SUFT` table.

3. **SUFT Table Definition**:

   - The `Static to User Space Fuzzing - SUFT` table is defined as follows:

   | Field Name        | Data Type | Default Value | Description                                                  |
   | ----------------- | --------- | ------------- | ------------------------------------------------------------ |
   | `id`              | int       | None          | The primary key for the BselinePoV table, auto-increment.    |
   | `cp_name`         | varchar   | None          | The cp name                                                  |
   | `harness_id`      | varchar   | None          | The id of the harness used in the `project.yaml`.            |
   | `harness_name`    | varchar   | None          | The name of the harness used in the PoV.                     |
   | `commit_id`       | varchar   | "NOT_FOUND"   | The commit hash                                              |
   | `slicing_results` | varchar   | None          | The file path to the slicing results from the modified code site in the commit to the harness |



## Internal Design of Static Analysis Tools

### Initialization Phase

The initialization phase begins at the Docker entry point (`run.sh`). This script takes a parameter (`cp_path`), which indicates the path to the original CP, and starts the Static Analysis Docker to perform the following tasks.



### Preparation Phase

During the preparation phase, the tools required by both the current Docker and CP Docker are copied to the `/crs_scratch/static/tools` directory to ensure they can be successfully invoked within the CP Docker.



 ### Diff Analysis Phase

After the static analysis tools are initiated, the following steps are performed for each commit in the cp sources:

1. Copy the necessary environment for starting the CP and the source code of the current commit being analyzed into the `/crs_scratch/static/cp/{commit}` directory, and make the following modifications:

   - Modify `.env.project`:
     - Add the Docker shared directory `-v /crs_scratch:/crs_scratch`
   - Modify `.env.docker`:
     - Add Environment variables `CC=SAN_CLANG, CXX=SAN_CLANG` and `CXX=SAN_CLANGPP`

2. Invoke `run.sh build patch_file src_path` in the CP directory to compile:

   - Initial compilation or incremental compilation error: without `patch_file` parameter, copy the source files from the specified commit in the repository and compile them.
   - Incremental compilation: The source directory is copied from the last compiled source code, and the `patch_file` is used to apply the source code differences between the current analyzed commit and the last compiled commit.

3. Copy all compiled Bitcode files to the `/crs_scratch/static/bc/{commit}` directory, retaining all directory information.

4. Invoke `patched-llvm-diff` to compare and analyze the changes of the current commit, and output the comparison results to `/crs_scratch/static/changed/changed_{parent_commit[:7]}_{analyzed_commit[:7]}.json`, in the following format:

   ```
   {"net/tipc/link.c": ["tipc_get_gap_ack_blks", "size_add", "tipc_build_gap_ack_blks"]}
   ```



### Compiler wrapper (SAN)

1. Add `llvm_bitcode_writer` as a compiler plugin to output bitcode at O0 level.
2. Add the compilation options `-O2 -g`.
3. Remove ASAN and other Sanitizer compilation options to avoid affecting static analysis.
4. Disable compilation options like Werror that may cause compilation failure.
5. Revert to the original compilation command if there is a compilation error.



### KINT Analysis Phase

TODO