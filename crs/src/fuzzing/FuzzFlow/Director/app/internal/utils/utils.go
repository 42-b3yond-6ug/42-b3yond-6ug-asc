package utils

import (
	"BugBuster/Director/internal/logger"
	"os"
	"os/exec"
	"strings"

	"go.uber.org/zap"
)

var log = logger.Logger

func CopyDirectory(sourceDir, destDir string) error {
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
