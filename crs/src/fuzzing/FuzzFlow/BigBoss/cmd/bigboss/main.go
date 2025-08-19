package main

import (
	"BugBuster/BigBoss/internal/aixcc"
	"BugBuster/BigBoss/internal/cp"
	"BugBuster/BigBoss/internal/dao"
	"BugBuster/BigBoss/internal/db"
	"BugBuster/BigBoss/internal/logger"
	"BugBuster/BigBoss/internal/processor"
	"context"
	"fmt"
	"io"
	"net/http"
	"os"
	"path/filepath"
	"strings"
	"sync"
	"time"

	"github.com/docker/docker/api/types/image" // Import the correct package for image.ListOptions
	"github.com/docker/docker/client"
	"github.com/google/uuid"
	"go.uber.org/zap"
)

var log = logger.Logger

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

func copyDind() error {
	// This function is used to sync the dind images to our own dind services.
	CRS_DIND_SERVICE_NODE2 := "tcp://crs-bruno:2375"
	CRS_DIND_SERVICE_NODE3 := "tcp://crs-cruno:2375"
	dindHostName := aixcc.DockerHost[strings.Index(aixcc.DockerHost, "//")+2:]

	pendDindHealth("crs-bruno:2375")
	pendDindHealth("crs-cruno:2375")
	pendDindHealth(dindHostName)

	imageStorageFolder := filepath.Join(aixcc.AixccCrsScratchSpace, "images")

	// Before start, we should ensure dind health
	// the equivelent command is "curl -sS --fail http://dind:2375/_ping"

	if err := os.MkdirAll(imageStorageFolder, 0755); err != nil {
		log.Fatal("Failed to create directory", zap.String("path", imageStorageFolder), zap.Error(err))
		return err
	}

	log.Info("Saving official dind images", zap.String("path", imageStorageFolder))
	officialClient, err := client.NewClientWithOpts(client.WithHost(aixcc.DockerHost), client.WithAPIVersionNegotiation())
	if err != nil {
		log.Error("Error creating official Docker client", zap.Error(err))
		return err
	}
	defer officialClient.Close()

	images, err := officialClient.ImageList(context.Background(), image.ListOptions{})
	if err != nil {
		log.Error("Error listing images", zap.Error(err))
		return err
	}

	for _, image := range images {
		imageName := image.RepoTags[0]
		log.Info("Saving image", zap.String("name", imageName))

		reader, err := officialClient.ImageSave(context.Background(), []string{imageName})
		if err != nil {
			log.Error("Error saving image", zap.String("name", imageName), zap.Error(err))
			continue
		}
		defer reader.Close()

		imageUUID := uuid.New().String()
		imagePath := filepath.Join(imageStorageFolder, fmt.Sprintf("%s.tar", imageUUID))
		outFile, err := os.Create(imagePath)
		if err != nil {
			log.Error("Error creating file", zap.String("path", imagePath), zap.Error(err))
			continue
		}
		defer outFile.Close()

		_, err = io.Copy(outFile, reader)
		if err != nil {
			log.Error("Error writing image to file", zap.String("name", imageName), zap.String("path", imagePath), zap.Error(err))
			continue
		}
	}

	for _, crsDindService := range []string{CRS_DIND_SERVICE_NODE2, CRS_DIND_SERVICE_NODE3} {
		log.Info("Loading dind images to CRS-DIND", zap.String("service", crsDindService))
		crsClient, err := client.NewClientWithOpts(client.WithHost(crsDindService), client.WithAPIVersionNegotiation())
		if err != nil {
			log.Error("Error creating CRS Docker client", zap.Error(err))
			return err
		}
		defer crsClient.Close()

		files, err := filepath.Glob(filepath.Join(imageStorageFolder, "*.tar"))
		if err != nil {
			log.Error("Error listing image files", zap.Error(err))
			return err
		}

		for _, file := range files {
			fmt.Printf("Loading image: %s\n", file)

			imageFile, err := os.Open(file)
			if err != nil {
				log.Error("Error opening image file", zap.String("file", file), zap.Error(err))
				continue
			}
			defer imageFile.Close()

			_, err = crsClient.ImageLoad(context.Background(), imageFile, true)
			if err != nil {
				log.Error("Error loading image", zap.String("file", file), zap.Error(err))
				continue
			}
		}
	}

	log.Info("Image sync completed")
	return nil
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
	log.Info("BugBuster FuzzLoop - BigBoss version 1.1.11, starting...")
	projects := cp.PrepareCP(ctx)

	if len(projects) == 0 {
		log.Info("No projects to process, exiting...")
		return
	}

	copyDind()
	pendAdminReady()
	err := db.Init()
	if err != nil {
		log.Fatal("Failed to initialize database", zap.Error(err))
	}

	err = db.DB.AutoMigrate(&dao.SeedGeneration{}, &dao.FuzzResult{})
	if err != nil {
		log.Fatal("Failed to migrate database", zap.Error(err))
	}

	var wg sync.WaitGroup

	// This for loop is useless because there will be only one project in the competition. But I left it here for the sake of the test.
	for cpFolder, config := range projects {
		wg.Add(1)
		go func(cpFolder string, config *cp.ProjectConfig) {
			defer wg.Done()
			p := processor.NewProcessor(cpFolder, config)
			p.Run(ctx)
		}(cpFolder, config)
	}

	wg.Wait()
	log.Info("All projects processed, exiting...")
}
