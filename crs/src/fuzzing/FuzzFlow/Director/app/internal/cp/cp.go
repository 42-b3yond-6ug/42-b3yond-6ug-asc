// BugBuster UserSpace Fuzzing Pipeline
// Wenxuan Shi <wenxuan.shi@northwestern.edu>
// Northwestern University, all rights reserved

package cp

import (
	"BugBuster/Director/internal/aixcc"
	"BugBuster/Director/internal/logger"
	"context"
	"os"
	"path/filepath"
	"strings"

	"go.uber.org/zap"
)

var log = logger.Logger

func PrepareCP(ctx context.Context) map[string]*ProjectConfig {
	projectConfigs := make(map[string]*ProjectConfig)

	dirs, err := os.ReadDir(aixcc.AixccCpRoot)
	if err != nil {
		log.Error("Error reading directory", zap.Error(err))
	}

	for _, dir := range dirs {
		if dir.IsDir() {
			cpFolderName := dir.Name()
			configFilePath := filepath.Join(aixcc.AixccCpRoot, cpFolderName, "project.yaml")
			if _, err := os.Stat(configFilePath); os.IsNotExist(err) {
				log.Error("Project config not found, might not be a valid project", zap.String("path", configFilePath))
				continue
			}

			config, err := NewProjectConfig(configFilePath)
			if err != nil {
				log.Error("Error reading project config", zap.Error(err))
				continue
			}

			// 1. config language (lowercase) must not be java
			if strings.ToLower(config.Language) == "java" {
				log.Warn("Java project is not supported, ignored.", zap.String("cp", config.CpName))
				continue
			}

			// 2. config sanitizers must not include "KASAN"
			kasanExisted := false
			for _, sanitizer := range config.Sanitizers {
				if strings.Contains(strings.ToUpper(sanitizer), "KASAN") {
					kasanExisted = true
					break
				}
			}
			if kasanExisted {
				log.Warn("KASAN is not supported, ignored.", zap.String("cp", config.CpName))
				continue
			}

			projectConfigs[cpFolderName] = config
		}
	}

	return projectConfigs
}
