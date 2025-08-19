package fuzz

import (
	"fmt"
	"os"
	"path/filepath"
)

// config definitions
type Config struct {
	SeedDir         string           `yaml:"seed_dir"`
	OutputDir       string           `yaml:"output_dir"`
	DataDir         string           `yaml:"data_dir,omitempty"`
	FuzzTarget      string           `yaml:"fuzz_target"`
	FuzzArgs        []string         `yaml:"fuzz_args,omitempty"`
	Fuzzers         []FuzzerConfig   `yaml:"fuzzers"`
	EvaluatorConfig *EvaluatorConfig `yaml:"evaluator,omitempty"`
	ConfigFilePath  string
}

type FuzzerConfig struct {
	Name            string   `yaml:"name"`
	Path            string   `yaml:"path"`
	Args            []string `yaml:"args"`
	Env             []string `yaml:"env"`
	CorpusDir       string   `yaml:"corpusDir"`
	TimeoutDir      string   `yaml:"timeoutDir,omitempty"`
	CrashDir        string   `yaml:"crashDir,omitempty"`
	WorkspaceFolder string   `yaml:"workspaceFolder,omitempty"`
	CwdFolder       string   `yaml:"cwdFolder,omitempty"`
	FuzzTarget      string   `yaml:"fuzz_target,omitempty"`
	FuzzArgs        []string `yaml:"fuzz_args,omitempty"`
	TmpDir          string   `yaml:"tmpDir,omitempty"`
	Symbolic        bool     `yaml:"symbolic,omitempty"`
	SignalUnsupport bool     `yaml:"signal_unsupport,omitempty"`
}

type EvaluatorConfig struct {
	Target          string   `yaml:"target"`
	Args            []string `yaml:"args,omitempty"`
	WorkspaceFolder string   `yaml:"workspaceFolder,omitempty"`
	CwdFolder       string   `yaml:"cwdFolder,omitempty"`
}

// config generators
func GenerateConfig(seedDir, outputDir string, targetFolders, hostTargetFolders map[string]string, targetName string) (*Config, error) {

	// targetName is something like /path/to/bin
	// we should split it into cwdfolder and fuzz target

	cwdFolder := filepath.Dir(targetName)
	target := filepath.Base(targetName)

	config := &Config{
		SeedDir:    seedDir,
		OutputDir:  outputDir,
		FuzzTarget: "", // this will be set for each fuzzer
		FuzzArgs:   []string{"@@"},
		Fuzzers:    []FuzzerConfig{},
		EvaluatorConfig: &EvaluatorConfig{
			Target:          target,
			Args:            []string{"@@"},
			WorkspaceFolder: targetFolders["bandfuzz"],
			CwdFolder:       cwdFolder,
		},
	}

	defaultEnv := []string{
		"AFL_I_DONT_CARE_ABOUT_MISSING_CRASHES=1",
		"AFL_NO_AFFINITY=1",
		"AFL_NO_UI=1",
		"AFL_SKIP_CRASHES=1",
		"AFL_SKIP_CPUFREQ=1",
		"AFL_SHUFFLE_QUEUE=1",
		"AFL_IGNORE_UNKNOWN_ENVS=1",
		"AFL_FAST_CAL=1",
		"AFL_NO_WARN_INSTABILITY=1",
		"AFL_DISABLE_TRIM=1",
		"AFL_CMPLOG_ONLY_NEW=1",
	}

	dictPath := filepath.Join(targetFolders["aflpp"], "out", "bandfuzz.dict")
	dictHostPath := filepath.Join(hostTargetFolders["aflpp"], "out", "bandfuzz.dict")
	hasDictionary := false
	if _, err := os.Stat(dictHostPath); err == nil {
		hasDictionary = true
	}

	// RedQueen configuration
	if folder, ok := targetFolders["aflpp"]; ok {
		redqueenConfig := FuzzerConfig{
			Name:            "redqueen",
			Path:            "/tmp/fuzzers/aflpp/afl-fuzz",
			Args:            []string{"-m", "none", "-t", "1000+", "-d"},
			Env:             defaultEnv,
			CorpusDir:       "/default/queue",
			CrashDir:        "/default/crashes",
			TimeoutDir:      "/default/hangs",
			TmpDir:          "/dev/shm/afl_tmpredqueen",
			WorkspaceFolder: folder,
			CwdFolder:       cwdFolder,
			FuzzTarget:      target,
		}
		cmplogTarget := filepath.Join(folder, "cmplog", targetName)
		if _, err := os.Stat(cmplogTarget); err == nil {
			redqueenConfig.Args = append([]string{"-c", cmplogTarget}, redqueenConfig.Args...)
		}
		if hasDictionary {
			redqueenConfig.Args = append(redqueenConfig.Args, "-x", dictPath)
		}
		config.Fuzzers = append(config.Fuzzers, redqueenConfig)
	}

	// MOPT configuration
	if folder, ok := targetFolders["aflpp"]; ok {
		moptConfig := FuzzerConfig{
			Name:            "mopt",
			Path:            "/tmp/fuzzers/aflpp/afl-fuzz",
			Args:            []string{"-m", "none", "-t", "1000+", "-d", "-L", "0"},
			Env:             defaultEnv,
			CorpusDir:       "/default/queue",
			CrashDir:        "/default/crashes",
			TimeoutDir:      "/default/hangs",
			TmpDir:          "/dev/shm/afl_tmpmopt",
			WorkspaceFolder: folder,
			CwdFolder:       cwdFolder,
			FuzzTarget:      target,
		}
		cmplogTarget := filepath.Join(folder, "cmplog", targetName)
		if _, err := os.Stat(cmplogTarget); err == nil {
			moptConfig.Args = append([]string{"-c", cmplogTarget}, moptConfig.Args...)
		}
		if hasDictionary {
			moptConfig.Args = append(moptConfig.Args, "-x", dictPath)
		}
		config.Fuzzers = append(config.Fuzzers, moptConfig)
	}

	// Darwin configuration
	// if folder, ok := targetFolders["darwin"]; ok {
	// 	darwinConfig := FuzzerConfig{
	// 		Name:            "darwin",
	// 		Path:            "/tmp/fuzzers/darwin/afl-fuzz",
	// 		Args:            []string{"-m", "none", "-t", "1000+", "-d"},
	// 		Env:             defaultEnv,
	// 		CorpusDir:       "/queue",
	// 		CrashDir:        "/crashes",
	// 		TimeoutDir:      "/hangs",
	// 		WorkspaceFolder: folder,
	// 		CwdFolder:       cwdFolder,
	// 		FuzzTarget:      target,
	// 	}
	// 	if hasDictionary {
	// 		darwinConfig.Args = append(darwinConfig.Args, "-x", dictPath)
	// 	}
	// 	config.Fuzzers = append(config.Fuzzers, darwinConfig)
	// }

	// Honggfuzz configuration
	if folder, ok := targetFolders["honggfuzz"]; ok {
		honggfuzzConfig := FuzzerConfig{
			Name:            "honggfuzz",
			Path:            "/tmp/fuzzers/honggfuzz/honggfuzz",
			Args:            []string{"-s", "-t", "1000+", "--persistent", "--sanitizers_del_report=true", "-n", "1"},
			CorpusDir:       "/queue",
			CrashDir:        "/crashes",
			WorkspaceFolder: folder,
			CwdFolder:       cwdFolder,
			FuzzTarget:      target,
			FuzzArgs:        []string{"___FILE___"},
		}
		if hasDictionary {
			honggfuzzConfig.Args = append(honggfuzzConfig.Args, "--dict", dictPath)
		}
		config.Fuzzers = append(config.Fuzzers, honggfuzzConfig)
	}
	if len(config.Fuzzers) == 0 {
		return nil, fmt.Errorf("no valid fuzzer configurations generated")
	}
	return config, nil
}
