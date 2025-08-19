package main

import (
	"BugBuster/Director/internal/aixcc"
	"BugBuster/Director/internal/cp"
	"BugBuster/Director/internal/dao"
	"BugBuster/Director/internal/db"
	"BugBuster/Director/internal/fuzz"
	"BugBuster/Director/internal/logger"
	"BugBuster/Director/internal/mock"
	"context"
	"fmt"
	"net/http"
	"os"
	"os/exec"
	"path/filepath"
	"strings"
	"sync"
	"time"

	"github.com/docker/docker/api/types/image" // Import the correct package for image.ListOptions
	"github.com/docker/docker/client"

	"go.uber.org/zap"
)

var log = logger.Logger

func PendingStaticAnalysisResults(ctx context.Context, cpName string, harnessID string) ([]string, error) {
	// block until the static analysis results are ready
	log.Info("Waiting for static analysis results", zap.String("cp_name", cpName), zap.String("harness_id", harnessID))
	staticAnalysisDao := dao.NewStaticAnalysisDAO(db.DB)
	ticker := time.NewTicker(1 * time.Minute)
	defer ticker.Stop()

	var slices []string

	for {
		select {
		case <-ctx.Done():
			return nil, ctx.Err()
		case <-ticker.C:
			isFinished, err := staticAnalysisDao.IsFinished(cpName)
			if err != nil {
				// Database error, quit
				log.Error("Failed to get slices", zap.Error(err), zap.String("cp_name", cpName), zap.String("harness_id", harnessID))
				return nil, fmt.Errorf("failed to get slices: %w", err)
			}
			if isFinished {
				slices, err = staticAnalysisDao.GetSlices(cpName, harnessID)
				if err != nil {
					// Database error, quit
					log.Error("Failed to get slices", zap.Error(err), zap.String("cp_name", cpName), zap.String("harness_id", harnessID))
					return nil, fmt.Errorf("failed to get slices: %w", err)
				}
				return slices, nil
			}
			// Static analysis is not finished yet, continue waiting
		}
	}
}

func PendingSeedGenerationResults(ctx context.Context, cpName string, harnessID string) (string, error) {
	// block until the seed generation results are ready
	log.Info("Waiting for seed generation results", zap.String("cp_name", cpName), zap.String("harness_id", harnessID))
	seedGenerationDao := dao.NewSeedGenerationDAO(db.DB)
	ticker := time.NewTicker(1 * time.Minute)
	defer ticker.Stop()

	tickerCount := 0

	for {
		select {
		case <-ctx.Done():
			return "", ctx.Err()
		case <-ticker.C:
			tickerCount++
			seedGen, err := seedGenerationDao.Get(cpName, harnessID)

			// Seed generation is finished
			if seedGen != "" && err == nil {
				return seedGen, nil
			}

			// Seed generation failed, or it's been 1 hours
			if tickerCount > 60 {
				// generate a fake seed and let the fuzzing continue
				log.Error("Failed to get seed generation result", zap.Error(err), zap.String("cp_name", cpName), zap.String("harness_id", harnessID))

				// todo: generate a fake seed and go on
				fakeSeedFolder := filepath.Join(aixcc.AixccCrsScratchSpace, "fake_seed")
				os.MkdirAll(fakeSeedFolder, 0755)
				// write a fake seed file "1.http"
				fakeSeedFile := filepath.Join(fakeSeedFolder, "1.http")
				fakeSeedContent := "GET / HTTP/1.1\r\nHost: localhost\r\nAccept: */*\r\n\r\n"

				err := os.WriteFile(fakeSeedFile, []byte(fakeSeedContent), 0644)
				if err != nil {
					log.Error("Failed to write fake seed file", zap.Error(err))
					return "", fmt.Errorf("failed to write fake seed file: %w", err)
				}
				return fakeSeedFolder, nil
			}
			// default: wait
			// do nothing.
		}
	}
}

func prepareEnv() {
	fuzzingScratchPath := filepath.Join(aixcc.AixccCrsScratchSpace, "fuzzing")
	os.MkdirAll(fuzzingScratchPath, 0755)
	cmd := exec.Command("cp", "/run_directed_fuzzing.sh", filepath.Join(fuzzingScratchPath, "run_directed_fuzzing.sh"))
	err := cmd.Run()
	if err != nil {
		log.Fatal("Failed to copy run_directed_fuzzing.sh", zap.Error(err))
	}
}

func pendDindHealth(host string) error {
	client := &http.Client{
		Timeout: 5 * time.Second,
	}
	url := fmt.Sprintf("http://%s/_ping", host)
	for {
		resp, err := client.Get(url)
		if err == nil && resp.StatusCode == http.StatusOK {
			resp.Body.Close()
			log.Info("Dind health check passed", zap.String("host", host))
			return nil
		}

		if err != nil {
			log.Warn("Dind health check failed", zap.String("host", host), zap.Error(err))
		} else {
			resp.Body.Close()
			log.Warn("Dind health check failed", zap.String("host", host), zap.Int("status", resp.StatusCode))
		}
		time.Sleep(10 * time.Second)
	}
}

func pendDindReady(host string, imageName string) error {
	log.Info("Waiting for dind to have the image", zap.String("host", host), zap.String("image", imageName))

	// wait until the dind has the image
	officialClient, err := client.NewClientWithOpts(client.WithHost(aixcc.DockerHost), client.WithAPIVersionNegotiation())
	if err != nil {
		log.Error("Error creating official Docker client", zap.Error(err))
		return err
	}
	defer officialClient.Close()

	for {
		images, err := officialClient.ImageList(context.Background(), image.ListOptions{})
		if err != nil {
			log.Error("Error listing images", zap.Error(err))
			return err
		}

		for _, image := range images {
			if strings.Contains(image.RepoTags[0], imageName) {
				return nil
			}
		}
		log.Info("Dind does not have the image yet", zap.String("host", host), zap.String("image", imageName))
		time.Sleep(10 * time.Second)
	}
}

func pendAdminReady() error {
	// wait until http://crs:5000/_health returns 200
	client := &http.Client{
		Timeout: 5 * time.Second,
	}
	url := "http://crs:5000/_health"
	for {
		resp, err := client.Get(url)
		if err == nil && resp.StatusCode == http.StatusOK {
			resp.Body.Close()
			log.Info("CRS-admin health check passed")
			return nil
		}

		if err != nil {
			log.Warn("CRS-admin health check failed", zap.Error(err))
		} else {
			resp.Body.Close()
			log.Warn("CRS-admin health check failed", zap.Int("status", resp.StatusCode))
		}
		time.Sleep(10 * time.Second)
	}
}

func main() {
	ctx := context.Background()
	log.Info("BugBuster FuzzLoop - Director version 1.1.11, starting...")

	// Projects: prepare and process
	projects := cp.PrepareCP(ctx)
	if len(projects) == 0 {
		log.Info("No projects to process, exiting...")
		return
	}

	prepareEnv()

	dindHostName := aixcc.DockerHost[strings.Index(aixcc.DockerHost, "//")+2:]
	pendAdminReady()
	pendDindHealth(dindHostName)

	// DataBase: init and migrate
	log.Info("Initializing database")
	if err := db.Init(); err != nil {
		log.Fatal("Failed to initialize database", zap.Error(err))
	}
	log.Info("Migrating database")
	if err := db.DB.AutoMigrate(&dao.SeedGeneration{}, &dao.FuzzResult{}, &dao.SUFT{}); err != nil {
		log.Fatal("Failed to migrate database", zap.Error(err))
	}

	wg := sync.WaitGroup{}

	log.Info("Processing projects")
	for cpRootFolder, config := range projects {
		log.Info("Processing project", zap.String("cp_name", config.CpName))
		pendDindReady(dindHostName, config.DockerImage)

		instanceCores := max(48/len(config.Harnesses), 1)

		for harnessId, harness := range config.Harnesses {
			wg.Add(1)
			go func(cpName string, harnessID string) {
				defer wg.Done()
				slices, err := PendingStaticAnalysisResults(ctx, cpName, harnessID)
				if err != nil {
					log.Error("Failed to get slices", zap.Error(err), zap.String("cp_name", cpName), zap.String("harness_id", harnessID))
					return
				}
				log.Info("Slices found", zap.String("cp_name", cpName), zap.String("harness_id", harnessID), zap.Strings("slices", slices))
				seeds, err := PendingSeedGenerationResults(ctx, cpName, harnessID)
				if err != nil {
					log.Error("Failed to get seeds", zap.Error(err), zap.String("cp_name", cpName), zap.String("harness_id", harnessID))
					return
				}
				log.Info("Seeds found", zap.String("cp_name", cpName), zap.String("harness_id", harnessID), zap.String("seeds", seeds))

				fuzz.RunDirectedFuzzing(cpRootFolder, config, harnessId, &harness, slices, seeds, instanceCores)

			}(config.CpName, harnessId)
		}
	}

	// Insert mock data for nginx
	if os.Getenv("MOCK") == "nginx" {
		mock.InsertMockDataForNginx()
	}

	wg.Wait()

	log.Info("BugBuster FuzzLoop - Director version 1.1.11, exiting...")
}
