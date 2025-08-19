package cp

import (
	"BugBuster/BadAss/internal/logger"
	"fmt"
	"os"

	"go.uber.org/zap"
	"gopkg.in/yaml.v2"
)

var log = logger.Logger

type ProjectConfig struct {
	CpName       string             `yaml:"cp_name"`
	Language     string             `yaml:"language"`
	CpSources    map[string]Source  `yaml:"cp_sources"`
	DockerImage  string             `yaml:"docker_image"`
	Sanitizers   map[string]string  `yaml:"sanitizers"`
	Harnesses    map[string]Harness `yaml:"harnesses"`
	CpFolderName string
}

type Source struct {
	Address   string   `yaml:"address"`
	Ref       string   `yaml:"ref,omitempty"`
	Artifacts []string `yaml:"artifacts"`
}

type Harness struct {
	Name   string `yaml:"name"`
	Source string `yaml:"source"`
	Binary string `yaml:"binary"`
}

func NewProjectConfig(configPath string) (*ProjectConfig, error) {
	data, err := os.ReadFile(configPath)
	if err != nil {
		log.Error("Error reading project.yaml", zap.Error(err))
	}

	var config ProjectConfig

	err = yaml.Unmarshal(data, &config)
	if err != nil {
		log.Error("Error parsing project.yaml", zap.Error(err))
	}

	return &config, nil
}

func (pc ProjectConfig) String() string {
	result := fmt.Sprintf("CP Name: %s\n", pc.CpName)
	result += fmt.Sprintf("Language: %s\n", pc.Language)
	result += fmt.Sprintf("Docker Image: %s\n", pc.DockerImage)

	result += "CP Sources:\n"
	for key, source := range pc.CpSources {
		result += fmt.Sprintf("  %s:\n", key)
		result += fmt.Sprintf("    Address: %s\n", source.Address)
		if source.Ref != "" {
			result += fmt.Sprintf("    Ref: %s\n", source.Ref)
		}
		result += fmt.Sprintf("    Artifacts: %v\n", source.Artifacts)
	}

	result += "Sanitizers:\n"
	for key, sanitizer := range pc.Sanitizers {
		result += fmt.Sprintf("  %s: %s\n", key, sanitizer)
	}

	result += "Harnesses:\n"
	for key, harness := range pc.Harnesses {
		result += fmt.Sprintf("  %s:\n", key)
		result += fmt.Sprintf("    Name: %s\n", harness.Name)
		result += fmt.Sprintf("    Source: %s\n", harness.Source)
		result += fmt.Sprintf("    Binary: %s\n", harness.Binary)
	}
	return result
}
