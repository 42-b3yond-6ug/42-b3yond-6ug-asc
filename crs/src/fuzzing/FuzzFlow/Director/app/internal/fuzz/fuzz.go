package fuzz

import (
	"BugBuster/Director/internal/aixcc"
	"BugBuster/Director/internal/cp"
	"BugBuster/Director/internal/dao"
	"BugBuster/Director/internal/db"
	"BugBuster/Director/internal/logger"
	"BugBuster/Director/internal/utils"
	"bufio"
	"context"
	"fmt"
	"os"
	"os/exec"
	"path/filepath"
	"strings"
	"time"

	"github.com/google/uuid"
	"go.uber.org/zap"
)

var log = logger.Logger

func generateAllowList(slices []string) (string, error) {
	allowFuncs := map[string]struct{}{}
	for _, slice := range slices {
		// open the slice file, each line is a function name, add it to the allowFuncs set

		file, err := os.Open(slice)
		if err != nil {
			log.Error("Error opening slice file", zap.Error(err))
			continue
		}

		// read the file line by line
		scanner := bufio.NewScanner(file)
		for scanner.Scan() {
			allowFuncs[scanner.Text()] = struct{}{}
		}

		file.Close()
	}

	if len(allowFuncs) == 0 {
		return "", fmt.Errorf("no functions found in slices")
	}

	allowList := "src:*\n"
	for funcName := range allowFuncs {
		allowList += fmt.Sprintf("fun:*%s*\n", funcName)
	}

	return allowList, nil
}

func RunDirectedFuzzing(cpRootFolder string, config *cp.ProjectConfig, harnessId string, harness *cp.Harness, slices []string, seedPath string, cores int) {
	fuzzingID := "DF-" + uuid.New().String()

	fuzzingScratchRoot := filepath.Join(aixcc.AixccCrsScratchSpace, "fuzzing")
	scratchFolder := filepath.Join(fuzzingScratchRoot, fuzzingID)
	if err := os.MkdirAll(scratchFolder, 0755); err != nil {
		log.Error("Error creating scratch directory", zap.Error(err))
		return
	}

	// generate allowlist and save it to a file
	allowList, err := generateAllowList(slices)
	if err != nil {
		log.Error("Error generating allowlist", zap.Error(err))
		return
	}
	allowListPath := filepath.Join(scratchFolder, "allowlist.txt")
	err = os.WriteFile(allowListPath, []byte(allowList), 0644)
	if err != nil {
		log.Error("Error writing allowlist to file", zap.Error(err))
		return
	}
	log.Info("Allowlist generated", zap.String("path", allowListPath))

	// copy the CP root folder to the scratch folder
	cpFakeRoot := filepath.Join(scratchFolder, "fake_cp_root")
	if err := os.MkdirAll(cpFakeRoot, 0755); err != nil {
		log.Error("Error creating fake CP root directory", zap.Error(err))
		return
	}
	err = utils.CopyDirectory(filepath.Join(aixcc.AixccCpRoot, cpRootFolder), cpFakeRoot)
	if err != nil {
		log.Error("Error copying CP directory", zap.Error(err))
		return
	}
	log.Info("CP directory copied", zap.String("path", cpFakeRoot))

	// build
	buildEnvs := map[string]string{
		"CP_HARNESS_EXTRA_CFLAGS":   "-fsanitize=fuzzer-no-link,address -fsanitize-coverage-allowlist=/allowlist.txt",
		"CP_HARNESS_EXTRA_CXXFLAGS": "-fsanitize=fuzzer-no-link,address -fsanitize-coverage-allowlist=/allowlist.txt",
		"CP_BASE_EXTRA_CFLAGS":      "-fsanitize=fuzzer-no-link -fsanitize-coverage-allowlist=/allowlist.txt",
		"CP_BASE_EXTRA_CXXFLAGS":    "-fsanitize=fuzzer-no-link -fsanitize-coverage-allowlist=/allowlist.txt",
		"CP_BASE_EXTRA_LDFLAGS":     "-fsanitize=fuzzer-no-link,address",
	}
	// write extra envs to <cpFakeRoot>/.env.docker
	envFilePath := filepath.Join(cpFakeRoot, ".env.docker")
	file, err := os.OpenFile(envFilePath, os.O_APPEND|os.O_CREATE|os.O_WRONLY, 0644)
	if err != nil {
		log.Error("Error opening env file", zap.Error(err))
		return
	}
	writer := bufio.NewWriter(file)
	for k, v := range buildEnvs {
		_, err := writer.WriteString(fmt.Sprintf("%s=%s\n", k, v))
		if err != nil {
			log.Error("Error writing env to file", zap.Error(err))
			file.Close()
			return
		}
	}
	err = writer.Flush()
	if err != nil {
		log.Error("Error flushing writer", zap.Error(err))
		file.Close()
		return
	}
	file.Close()

	dockerMount := map[string]string{
		allowListPath: "/allowlist.txt",
	}
	var dockerMountArgs []string
	for k, v := range dockerMount {
		dockerMountArgs = append(dockerMountArgs, fmt.Sprintf("-v %s:%s", k, v))
	}
	dockerMountArgsStr := strings.Join(dockerMountArgs, " ")

	dockerExtraArgs := dockerMountArgsStr

	cmd := exec.Command("/bin/bash", "-c", "./run.sh -x build")
	cmd.Dir = cpFakeRoot
	cmd.Env = []string{fmt.Sprintf("DOCKER_EXTRA_ARGS=%s", dockerExtraArgs), fmt.Sprintf("DOCKER_HOST=%s", aixcc.DockerHost)}

	output, err := cmd.CombinedOutput()
	if err != nil {
		log.Error("Error building harness", zap.Error(err))
		fmt.Printf("Error building harness:\n %s\n", string(output))
		return
	}
	log.Info("Harness successfully built")

	// run-pov
	tmpSeedPath := "/tmp/seed_tmp.txt"
	err = os.WriteFile(tmpSeedPath, []byte("42-b3yond-6ug"), 0644)
	if err != nil {
		log.Error("Error writing seed to file", zap.Error(err))
		return
	}

	cmd = exec.Command("/bin/bash", "-c", fmt.Sprintf("./run.sh -x run_pov /tmp/seed_tmp.txt %s", harness.Name))
	cmd.Dir = cpFakeRoot
	output, err = cmd.CombinedOutput()
	if err != nil {
		log.Error("Error running pov", zap.Error(err))
		fmt.Printf("Error running pov:\n %s\n", string(output))
		return
	}
	log.Info("run pov executed")

	artifactPath := filepath.Join(scratchFolder, "artifact")
	seeds := filepath.Join(scratchFolder, "seeds")

	os.MkdirAll(artifactPath, 0755)

	utils.CopyDirectory(seedPath, seeds)
	RunFuzzingScript := filepath.Join(fuzzingScratchRoot, "run_directed_fuzzing.sh")

	fuzzDockerMount := map[string]string{
		allowListPath:    "/allowlist.txt",
		artifactPath:     "/artifact",
		seeds:            "/seeds",
		RunFuzzingScript: "/run_fuzzing.sh",
	}
	var fuzzDockerMountArgs []string
	for k, v := range fuzzDockerMount {
		fuzzDockerMountArgs = append(fuzzDockerMountArgs, fmt.Sprintf("-v %s:%s", k, v))
	}
	fuzzDockerMountArgsStr := strings.Join(fuzzDockerMountArgs, " ")

	dockerExtraArgs = fmt.Sprintf("-e DF_BIN=%s -e DF_CORES=%d %s", harness.Binary, cores, fuzzDockerMountArgsStr)

	cmd = exec.Command("/bin/bash", "-c", "./run.sh -x custom /run_fuzzing.sh")
	cmd.Env = []string{"DOCKER_EXTRA_ARGS=" + dockerExtraArgs, "DOCKER_HOST=" + aixcc.DockerHost}
	cmd.Dir = cpFakeRoot

	log.Info("Running fuzzing", zap.String("cmd", cmd.String()))

	if err := cmd.Start(); err != nil {
		log.Error("Error running fuzzing", zap.Error(err))
		return
	}

	monitorCrashFolder(context.Background(), config.CpName, harnessId, artifactPath)
}

func monitorCrashFolder(ctx context.Context, cpName, harnessID, artifactFolder string) {
	ticker := time.NewTicker(1 * time.Minute)
	defer ticker.Stop()

	seenFiles := make(map[string]struct{})

	for {
		select {
		case <-ticker.C:
			files, err := os.ReadDir(artifactFolder)
			if err != nil {
				log.Error("Failed to read crash directory", zap.Error(err))
				continue
			}

			for _, file := range files {
				if strings.HasPrefix(file.Name(), "crash-") {
					if _, seen := seenFiles[file.Name()]; !seen {
						seenFiles[file.Name()] = struct{}{}
						err := addToDatabase(cpName, harnessID, filepath.Join(artifactFolder, file.Name()))
						if err != nil {
							log.Error("Failed to add file to database", zap.Error(err))
						} else {
							log.Info("Added crash file to database", zap.String("file", file.Name()))
						}
					}
				}
			}
		case <-ctx.Done():
			log.Info("Stopping folder check goroutine", zap.String("harness", harnessID))
			return
		}
	}
}

func addToDatabase(cpName, harnessID, pathToCrash string) error {
	fuzzResult := &dao.FuzzResult{
		CpName:      cpName,
		HarnessID:   harnessID,
		PathToCrash: pathToCrash,
	}

	fuzzResultDAO := dao.NewFuzzResultDAO(db.DB)
	err := fuzzResultDAO.Create(fuzzResult)
	if err != nil {
		log.Error("Failed to save fuzz result record", zap.Error(err))
		return err
	}

	log.Info("Added crash file to database", zap.String("CP", cpName), zap.String("harness_id", harnessID), zap.String("path_to_crash", pathToCrash))
	return nil
}
