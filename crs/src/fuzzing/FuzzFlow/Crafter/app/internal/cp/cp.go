package cp

import (
	"BugBuster/Crafter/internal/aixcc"
	"BugBuster/Crafter/internal/logger"
	"context"
	"fmt"
	"os"
	"os/exec"
	"path/filepath"
	"strings"
	"sync"
	"time"

	"go.uber.org/zap"
)

var log = logger.Logger

func copyDirectory(sourceDir, destDir string) error {
	err := os.MkdirAll(destDir, 0755)
	if err != nil {
		log.Error("Error creating destination directory", zap.Error(err))
		return err
	}
	if !strings.HasSuffix(sourceDir, "/") {
		sourceDir += "/"
	}
	cmd := exec.Command("rsync", "-av", "--delete", sourceDir, destDir)
	output, err := cmd.CombinedOutput()
	if err != nil {
		log.Error("Error executing rsync", zap.Error(err), zap.String("output", string(output)))
		return err
	}
	log.Info("Directory copied successfully", zap.String("source", sourceDir), zap.String("destination", destDir))
	return nil
}

func (p *ProjectConfig) buildWithEntryPoint(ctx context.Context, entrypoint string, fakeCpRoot string) {
	orig_entrypoint, err := getEntrypoint(ctx, p.DockerImage)
	if err != nil {
		log.Error("Error getting entrypoint", zap.Error(err))
		return
	}

	prebuiltPath := filepath.Join(aixcc.AixccCrsScratchSpace, "fuzzing", "fuzzflow-prebuilt")

	mount := map[string]string{
		prebuiltPath: "/fuzzflow-prebuilt",
	}

	var mountStr []string
	for k, v := range mount {
		mountStr = append(mountStr, fmt.Sprintf("-v %s:%s", k, v))
	}

	envVars := map[string]string{
		"ORIG_ENTRY": orig_entrypoint,
	}
	var envStr []string
	for k, v := range envVars {
		envStr = append(envStr, fmt.Sprintf("-e %s=%s", k, v))
	}

	entrypointStr := fmt.Sprintf("--entrypoint=%s", entrypoint)

	dockerExtraArgs := strings.Join(append(append(mountStr, envStr...), entrypointStr), " ")
	dockerHost := os.Getenv("DOCKER_HOST")

	cmd := exec.Command("/bin/bash", "-c", "./run.sh -x build")
	cmd.Dir = fakeCpRoot
	cmd.Env = append(os.Environ(),
		fmt.Sprintf("DOCKER_EXTRA_ARGS=%s", dockerExtraArgs),
		fmt.Sprintf("DOCKER_HOST=%s", dockerHost),
	)

	if output, err := cmd.CombinedOutput(); err != nil {
		fmt.Printf("Error building CP: %s\n", output)
		log.Error("Error starting CP", zap.Error(err))
		return
	}

	// Further more, for each harness, we need to execute `run_pov`, so the necessary files are generated
	for _, harness := range p.Harnesses {
		harnessName := harness.Name
		blobPath := filepath.Join("/tmp", "blob_file")
		err := os.WriteFile(blobPath, []byte("42-b3yond-6ug"), 0644)
		if err != nil {
			log.Error("Error creating blob file", zap.Error(err))
			return
		}
		ctx_timeout, cancel := context.WithTimeout(ctx, 60*time.Second)
		defer cancel()

		cmd := exec.CommandContext(ctx_timeout, "/bin/bash", "-c", fmt.Sprintf("./run.sh -x run_pov %s %s", blobPath, harnessName))
		cmd.Dir = fakeCpRoot
		dockerExtraArgs := "-e FUZZER_CMD_OPTS=''"
		cmd.Env = append(os.Environ(), fmt.Sprintf("DOCKER_HOST=%s", dockerHost), fmt.Sprintf("DOCKER_EXTRA_ARGS=%s", dockerExtraArgs))

		if output, err := cmd.CombinedOutput(); err != nil {
			log.Error("Error running pov", zap.Error(err))
			fmt.Printf("Error message: %s\n", output)
		}
	}

	log.Info("CP ran successfully")
}

func (p *ProjectConfig) buildWithFuzzerAndVersion(ctx context.Context, fuzzer string, version string) {
	fuzzCraftPath := filepath.Join(aixcc.AixccCrsScratchSpace, "fuzzing", "craft")
	entrypoint := fmt.Sprintf("/fuzzflow-prebuilt/hooks/%s/%s.sh", version, fuzzer)
	fakeCpRoot := filepath.Join(fuzzCraftPath, p.CpFolderName, fuzzer, "fake_cp_root")
	p.buildWithEntryPoint(ctx, entrypoint, fakeCpRoot)
}

func (p *ProjectConfig) buildWithFuzzer(ctx context.Context, fuzzer string) ([]string, string, error) {
	fuzzCraftPath := filepath.Join(aixcc.AixccCrsScratchSpace, "fuzzing", "craft")
	fakeCpRoot := filepath.Join(fuzzCraftPath, p.CpFolderName, fuzzer, "fake_cp_root")
	copyDirectory(filepath.Join(aixcc.AixccCpRoot, p.CpFolderName), fakeCpRoot)
	cmd := exec.Command("/bin/bash", "-c", "./run.sh -x custom cat /etc/os-release")
	cmd.Dir = fakeCpRoot
	output, err := cmd.CombinedOutput()
	if err != nil {
		log.Error("Error getting version", zap.Error(err), zap.String("output", string(output)))
		return nil, fakeCpRoot, err
	}
	log.Info("Version", zap.String("version", string(output)))

	// Parse the output to get the version
	version := ""
	lines := strings.Split(string(output), "\n")
	for _, line := range lines {
		if strings.HasPrefix(line, "VERSION_CODENAME=") {
			version = strings.TrimPrefix(line, "VERSION_CODENAME=")
			version = strings.Trim(version, "\"")
			break
		}
	}

	if version == "" {
		log.Error("Failed to extract version from /etc/os-release")
		return nil, fakeCpRoot, err
	}

	log.Info("Version detected", zap.String("version", version))

	p.buildWithFuzzerAndVersion(ctx, fuzzer, version)

	// checkout if the harness is built
	available_harnesses := make([]string, 0)
	for _, harness := range p.Harnesses {
		binary := harness.Binary
		expectedBinaryPath := filepath.Join(fakeCpRoot, binary)
		if _, err := os.Stat(expectedBinaryPath); os.IsNotExist(err) {
			log.Error("Harness binary not found", zap.String("binary", binary))
		} else {
			log.Info("Harness binary found", zap.String("fuzzer", fuzzer), zap.String("binary", binary))
			available_harnesses = append(available_harnesses, binary)
		}
	}

	return available_harnesses, fakeCpRoot, nil
}

func (p *ProjectConfig) Build(ctx context.Context) map[string]map[string]string {
	buildResult := make(map[string]map[string]string)
	buildResultMutex := sync.Mutex{}

	fuzzers := []string{"aflpp", "darwin", "bandfuzz"} // remove honggfuzz
	wg := sync.WaitGroup{}
	for _, fuzzer := range fuzzers {
		wg.Add(1)
		go func() {
			availableHarness, fakeCpRoot, err := p.buildWithFuzzer(ctx, fuzzer)
			if err != nil {
				log.Error("Error building with fuzzer", zap.Error(err))
			}

			buildResultMutex.Lock()
			defer buildResultMutex.Unlock()
			for _, harness := range availableHarness {
				if _, ok := buildResult[harness]; !ok {
					buildResult[harness] = make(map[string]string, 0)
				}
				buildResult[harness][fuzzer] = fakeCpRoot
			}
			wg.Done()
		}()
	}

	wg.Wait()
	return buildResult
}
