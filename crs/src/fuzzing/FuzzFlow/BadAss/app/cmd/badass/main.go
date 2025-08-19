package main

import (
	"BugBuster/BadAss/internal/aixcc"
	"BugBuster/BadAss/internal/cp"
	"BugBuster/BadAss/internal/fuzz"
	"BugBuster/BadAss/internal/logger"
	"context"
	"fmt"
	"net"
	"net/http"
	"os"
	"os/exec"
	"path/filepath"
	"strings"
	"time"

	"go.uber.org/zap"
	"google.golang.org/grpc"
	"google.golang.org/grpc/health"
	"google.golang.org/grpc/health/grpc_health_v1"

	pb "BugBuster/BadAss/internal/pb"
)

type server struct {
	pb.UnimplementedBadassServer
}

var log = logger.Logger

func (s *server) Fuzz(ctx context.Context, req *pb.FuzzRequest) (*pb.FuzzResponse, error) {
	cp_name := req.GetCp()
	binary := req.GetHarnessBinary()
	fuzzing_artifact_root := req.GetFuzzingArtifactRoot()
	seed_path := req.GetSeedPath()
	cores := int(req.GetCores())

	var project_config *cp.ProjectConfig
	var err error
	for _, artifact_root := range fuzzing_artifact_root {
		config_path := filepath.Join(artifact_root, "project.yaml")
		project_config, err = cp.NewProjectConfig(config_path)
		if err != nil {
			log.Error("Error reading project.yaml", zap.Error(err))
			continue
		}
		break
	}

	if project_config == nil {
		log.Error("None of the project.yaml is parsed successfully. Fuzzing failed.")
		return &pb.FuzzResponse{
			FuzzingSuccess: false,
		}, nil
	}

	log.Info("Received general fuzzing request", zap.String("cp", cp_name), zap.String("binary", binary), zap.Any("fuzzing_artifact_root", fuzzing_artifact_root), zap.String("seed_path", seed_path))
	fm := fuzz.NewFuzzingManager(project_config, binary, fuzzing_artifact_root, seed_path)
	outputDir, err := fm.RunGeneralFuzz(ctx, cores)
	if err != nil {
		log.Error("Error running general fuzzing", zap.Error(err))
		return &pb.FuzzResponse{
			FuzzingSuccess: false,
		}, nil
	}
	return &pb.FuzzResponse{
		FuzzingSuccess: true,
		BandfuzzOutput: outputDir,
	}, nil
}

func (s *server) Stop(ctx context.Context, req *pb.StopRequest) (*pb.StopResponse, error) {
	log.Info("Received stop request")

	return &pb.StopResponse{
		StopSuccess: true,
	}, nil
}

func prepareEnvironment() {
	sourceDir := "/BANDFUZZplusplus"
	destDir := filepath.Join(aixcc.AixccCrsScratchSpace, "fuzzing", "fuzzflow-prebuilt")
	err := os.MkdirAll(destDir, 0755)
	if err != nil {
		log.Fatal("Error creating destination directory", zap.Error(err))
		return
	}
	cmd := exec.Command("rsync", "-av", sourceDir, destDir)
	_, err = cmd.CombinedOutput()
	if err != nil {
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
	log.Info("BugBuster FuzzLoop - BadAss (BandFuzz as a service) version 1.1.11, starting...")
	prepareEnvironment()

	dindHostName := aixcc.DockerHost[strings.Index(aixcc.DockerHost, "//")+2:]
	pendDindHealth(dindHostName)

	lis, err := net.Listen("tcp", ":9002")
	if err != nil {
		log.Error("failed to listen", zap.Error(err))
	}

	s := grpc.NewServer()
	pb.RegisterBadassServer(s, &server{})

	// Register health check service
	grpc_health_v1.RegisterHealthServer(s, health.NewServer())

	log.Info("server listening", zap.String("address", lis.Addr().String()))
	if err := s.Serve(lis); err != nil {
		log.Error("failed to serve", zap.Error(err))
	}

}
