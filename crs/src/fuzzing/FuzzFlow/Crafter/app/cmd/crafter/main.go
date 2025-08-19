// Crafter - A tool for crafting different fuzzing harnesses
// Author: Wenxuan Shi <wenxuan.shi@northwestern.edu>
// Northwestern University, All Rights Reserved

package main

import (
	"context"
	"fmt"
	"net"
	"net/http"
	"os"
	"os/exec"
	"path/filepath"
	"strings"
	"time"

	"BugBuster/Crafter/internal/aixcc"
	"BugBuster/Crafter/internal/cp"
	"BugBuster/Crafter/internal/logger"
	pb "BugBuster/Crafter/internal/pb"

	"go.uber.org/zap"
	"google.golang.org/grpc"
	"google.golang.org/grpc/health"
	"google.golang.org/grpc/health/grpc_health_v1"
)

type server struct {
	pb.UnimplementedCrafterServer
}

var log = logger.Logger

func (s *server) Craft(ctx context.Context, req *pb.CraftRequest) (*pb.CraftResponse, error) {
	cp_folder_name := req.GetCp()
	project_config, err := cp.NewProjectConfig(filepath.Join(aixcc.AixccCpRoot, cp_folder_name, "project.yaml"), cp_folder_name)
	if err != nil {
		log.Error("Error reading project.yaml", zap.Error(err))
		return nil, err
	}

	build_results := project_config.Build(ctx)

	harness_results := make([]*pb.HarnessResult, 0)
	for harness_binary, fuzzing_artifact_root := range build_results {
		harness_result := pb.HarnessResult{
			HarnessBinary:       harness_binary,
			FuzzingArtifactRoot: fuzzing_artifact_root,
		}
		harness_results = append(harness_results, &harness_result)
	}
	return &pb.CraftResponse{
		HarnessResults: harness_results,
	}, nil
}

func prepareEnvironment() {
	sourceDir := "/fuzzflow-prebuilt/"
	destDir := fmt.Sprintf("%s/fuzzing/fuzzflow-prebuilt/", aixcc.AixccCrsScratchSpace)
	err := os.MkdirAll(destDir, 0755)
	if err != nil {
		log.Fatal("Error creating destination directory", zap.Error(err))
		return
	}
	cmd := exec.Command("rsync", "-av", sourceDir, destDir)
	output, err := cmd.CombinedOutput()
	if err != nil {
		fmt.Println(string(output))
		log.Fatal("Error executing rsync", zap.Error(err))
		return
	}
	log.Info("Environment prepared successfully.")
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

func main() {
	log.Info("BugBuster FuzzLoop - Crafter version 1.1.11, starting...")
	prepareEnvironment()

	dindHostName := aixcc.DockerHost[strings.Index(aixcc.DockerHost, "//")+2:]
	pendDindHealth(dindHostName)

	lis, err := net.Listen("tcp", ":9002")
	if err != nil {
		log.Error("failed to listen", zap.Error(err))
	}

	s := grpc.NewServer()
	pb.RegisterCrafterServer(s, &server{})

	// Register health check service
	grpc_health_v1.RegisterHealthServer(s, health.NewServer())

	log.Info("server listening", zap.String("address", lis.Addr().String()))
	if err := s.Serve(lis); err != nil {
		log.Error("failed to serve", zap.Error(err))
	}
}
