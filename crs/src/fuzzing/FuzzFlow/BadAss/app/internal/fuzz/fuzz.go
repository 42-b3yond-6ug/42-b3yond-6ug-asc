package fuzz

import (
	"BugBuster/BadAss/internal/aixcc"
	"BugBuster/BadAss/internal/cp"
	"BugBuster/BadAss/internal/logger"
	"context"
	"fmt"
	"os"
	"os/exec"
	"path/filepath"
	"strings"

	"github.com/google/uuid"
	"go.uber.org/zap"
	"gopkg.in/yaml.v2"
)

var log = logger.Logger

const (
	fuzzingMappedRoot = "/com.whexy.fuzzing"
	mapped_seedsPath  = "/seeds"
	mapped_outputPath = "/bandfuzz-output"
)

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

func detectVersion(cpRoot string) (string, error) {
	cmd := exec.Command("/bin/bash", "-c", "./run.sh -x custom cat /etc/os-release")
	cmd.Dir = cpRoot
	output, err := cmd.CombinedOutput()
	if err != nil {
		log.Error("Error getting version", zap.Error(err), zap.String("output", string(output)))
		return "", err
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
		err := fmt.Errorf("failed to extract version from /etc/os-release")
		return "", err
	}

	log.Info("Version detected", zap.String("version", version))
	return version, nil
}

type FuzzingManager struct {
	ProjectConfig       *cp.ProjectConfig
	HarnessBinary       string
	FuzzingArtifactRoot map[string]string
	SeedPath            string
	FuzzingID           string
	ScratchFolder       string
	OutputDir           string
	Version             string
	TargetFolders       map[string]string
	HostTargetFolders   map[string]string
	InjectTargetFolder  string
}

func NewFuzzingManager(projectConfig *cp.ProjectConfig, harnessBinary string, fuzzingArtifactRoot map[string]string, seedPath string) *FuzzingManager {
	fuzzingID := "GF-" + uuid.New().String()
	fuzzingScratchRoot := filepath.Join(aixcc.AixccCrsScratchSpace, "fuzzing")
	return &FuzzingManager{
		ProjectConfig:       projectConfig,
		HarnessBinary:       harnessBinary,
		FuzzingArtifactRoot: fuzzingArtifactRoot,
		SeedPath:            seedPath,
		FuzzingID:           fuzzingID,
		ScratchFolder:       filepath.Join(fuzzingScratchRoot, fuzzingID),
		TargetFolders:       make(map[string]string),
		HostTargetFolders:   make(map[string]string),
	}
}

func (fm *FuzzingManager) RunGeneralFuzz(ctx context.Context, cores int) (string, error) {
	if err := fm.createFuzzingScratchFolder(); err != nil {
		return "", err
	}

	if err := fm.prepareFuzzingArtifacts(); err != nil {
		return "", err
	}

	fm.OutputDir = filepath.Join(fm.ScratchFolder, "bandfuzz-output")
	if err := fm.generateAndWriteConfig(); err != nil {
		return "", err
	}

	if err := fm.runFuzzingCommand(ctx, cores); err != nil {
		return "", err
	}

	log.Info("Fuzzing started successfully")
	return fm.OutputDir, nil
}

func (fm *FuzzingManager) createFuzzingScratchFolder() error {
	err := os.MkdirAll(fm.ScratchFolder, 0755)
	if err != nil {
		log.Error("Error creating fuzzing scratch folder", zap.Error(err))
		return err
	}
	return nil
}

func (fm *FuzzingManager) prepareFuzzingArtifacts() error {
	for fuzzer, artifactPath := range fm.FuzzingArtifactRoot {
		if !fm.harnessBinaryExists(artifactPath) {
			log.Error("Harness binary not found in artifact root, skipping", zap.String("harness_binary", fm.HarnessBinary), zap.String("fuzzer", fuzzer), zap.String("artifact_root", artifactPath))
			continue
		}

		log.Info("Copying fuzzing artifacts", zap.String("fuzzer", fuzzer), zap.String("cp_root", artifactPath))
		destPath := filepath.Join(fm.ScratchFolder, fuzzer)
		if err := copyDirectory(artifactPath, destPath); err != nil {
			return err
		}

		fm.TargetFolders[fuzzer] = filepath.Join(fuzzingMappedRoot, fuzzer)
		fm.HostTargetFolders[fuzzer] = filepath.Join(fm.ScratchFolder, fuzzer)

		if fm.InjectTargetFolder == "" {
			fm.InjectTargetFolder = destPath
		}

		if fm.Version == "" {
			fm.Version, _ = detectVersion(destPath)
		}
	}
	return nil
}

func (fm *FuzzingManager) harnessBinaryExists(artifactRoot string) bool {
	_, err := os.Stat(filepath.Join(artifactRoot, fm.HarnessBinary))
	return !os.IsNotExist(err)
}

func (fm *FuzzingManager) generateAndWriteConfig() error {
	config, err := GenerateConfig(mapped_seedsPath, mapped_outputPath, fm.TargetFolders, fm.HostTargetFolders, fm.HarnessBinary)
	if err != nil {
		log.Error("Error generating config", zap.Error(err))
		return err
	}

	configFile := filepath.Join(fm.ScratchFolder, "config.yaml")
	configBytes, err := yaml.Marshal(config)
	if err != nil {
		log.Error("Error marshaling config to YAML", zap.Error(err))
		return err
	}

	if err := os.WriteFile(configFile, configBytes, 0644); err != nil {
		log.Error("Error writing config file", zap.Error(err))
		return err
	}

	return nil
}

func (fm *FuzzingManager) runFuzzingCommand(ctx context.Context, cores int) error {
	dockerExtraArgs := fm.buildDockerExtraArgs(cores)
	dockerHost := aixcc.DockerHost

	cmd := exec.Command("/bin/bash", "-c", "./run.sh -x custom /BANDFUZZplusplus/start-bandfuzz.sh")
	cmd.Dir = fm.InjectTargetFolder
	cmd.Env = append(os.Environ(),
		fmt.Sprintf("DOCKER_EXTRA_ARGS=%s", dockerExtraArgs),
		fmt.Sprintf("DOCKER_HOST=%s", dockerHost),
	)
	cmd.Stdout = os.Stdout
	cmd.Stderr = os.Stderr

	log.Info("Running fuzzing", zap.String("cmd", cmd.String()))

	if err := cmd.Start(); err != nil {
		log.Error("error running CP", zap.Error(err))
		return fmt.Errorf("error starting CP: %w", err)
	}

	return nil
}

func (fm *FuzzingManager) buildDockerExtraArgs(cores int) string {
	envVars := map[string]string{
		"GF_CORES": fmt.Sprintf("%d", cores),
	}

	bandfuzzPath := filepath.Join(aixcc.AixccCrsScratchSpace, "fuzzing", "fuzzflow-prebuilt", "BANDFUZZplusplus")
	fuzzerPath := filepath.Join(aixcc.AixccCrsScratchSpace, "fuzzing", "fuzzflow-prebuilt", fm.Version, "fuzzers")
	mounts := map[string]string{
		fm.ScratchFolder: fuzzingMappedRoot,
		fm.SeedPath:      mapped_seedsPath,
		fm.OutputDir:     mapped_outputPath,
		bandfuzzPath:     "/BANDFUZZplusplus",
		fuzzerPath:       "/tmp/fuzzers",
	}

	var args []string
	for k, v := range mounts {
		args = append(args, fmt.Sprintf("-v %s:%s", k, v))
	}
	for k, v := range envVars {
		args = append(args, fmt.Sprintf("-e %s=%s", k, v))
	}

	// enable privileged mode for ptrace
	args = append(args, "--privileged")

	dockerExtraArgs := strings.Join(args, " ")
	log.Info("Docker extra args", zap.String("docker_extra_args", dockerExtraArgs))
	return dockerExtraArgs
}
