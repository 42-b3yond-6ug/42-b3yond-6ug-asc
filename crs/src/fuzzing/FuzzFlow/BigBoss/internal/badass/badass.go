package badass

import (
	"BugBuster/BigBoss/internal/logger"
	context "context"
	"errors"
	"time"

	"go.uber.org/zap"
	grpc "google.golang.org/grpc"
	"google.golang.org/grpc/credentials/insecure"
	"google.golang.org/grpc/health/grpc_health_v1"
)

var log = logger.Logger

func healthCheck(ctx context.Context) bool {
	conn, err := grpc.NewClient("crs-badass:9002", grpc.WithTransportCredentials(insecure.NewCredentials()))
	if err != nil {
		log.Error("Failed to connect to Badass service", zap.Error(err))
		return false
	}
	defer conn.Close()

	healthClient := grpc_health_v1.NewHealthClient(conn)
	ctx, cancel := context.WithTimeout(ctx, 5*time.Second)
	defer cancel()

	healthClientResponse, err := healthClient.Check(ctx, &grpc_health_v1.HealthCheckRequest{})
	if err != nil {
		log.Error("Failed to check health", zap.Error(err))
		return false
	}

	return healthClientResponse.Status == grpc_health_v1.HealthCheckResponse_SERVING
}

func blockUntilHealthy(ctx context.Context) {
	for {
		select {
		case <-ctx.Done():
			return
		default:
			if healthCheck(ctx) {
				log.Info("Badass service is healthy")
				return
			}
			log.Warn("Badass service is not healthy, retrying...")
			time.Sleep(10 * time.Second)
		}
	}
}

// Badass will return the output folder of BandFuzz
func Badass(ctx context.Context, cpFolder string, harnessBinary string, seedsPath string, fuzzingArtifacts map[string]string, cores int) (string, error) {
	blockUntilHealthy(ctx)
	conn, err := grpc.NewClient("crs-badass:9002", grpc.WithTransportCredentials(insecure.NewCredentials()))
	if err != nil {
		log.Error("Failed to connect to Badass service", zap.Error(err))
		return "", err
	}
	defer conn.Close()
	client := NewBadassClient(conn)

	req := &FuzzRequest{
		Cp:                  cpFolder,
		FuzzingArtifactRoot: fuzzingArtifacts,
		HarnessBinary:       harnessBinary,
		SeedPath:            seedsPath,
		Cores:               int32(cores),
	}
	res, err := client.Fuzz(ctx, req)
	if err != nil {
		log.Error("Failed to fuzz project", zap.Error(err))
		return "", err
	}
	if !res.GetFuzzingSuccess() {
		log.Error("Failed to fuzz project")
		return "", errors.New("failed to fuzz project")
	}

	return res.GetBandfuzzOutput(), nil
}
