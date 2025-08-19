package seedgen

import (
	"BugBuster/BigBoss/internal/cp"
	"BugBuster/BigBoss/internal/logger"
	"context"
	"fmt"
	"time"

	"go.uber.org/zap"
	"google.golang.org/grpc"
	"google.golang.org/grpc/credentials/insecure"
	"google.golang.org/grpc/health/grpc_health_v1"
)

var log = logger.Logger

func healthCheck(ctx context.Context) bool {
	conn, err := grpc.NewClient("crs-seedgen:9001", grpc.WithTransportCredentials(insecure.NewCredentials()))
	if err != nil {
		log.Error("Failed to connect to SeedGen service", zap.Error(err))
		return false
	}
	defer conn.Close()

	healthClient := grpc_health_v1.NewHealthClient(conn)

	ctx, cancel := context.WithTimeout(ctx, 5*time.Second)
	defer cancel()

	healthCheckResponse, err := healthClient.Check(ctx, &grpc_health_v1.HealthCheckRequest{})
	if err != nil {
		log.Error("Failed to check health", zap.Error(err))
		return false
	}

	return healthCheckResponse.Status == grpc_health_v1.HealthCheckResponse_SERVING
}

func blockUntilHealthy(ctx context.Context) {
	for {
		select {
		case <-ctx.Done():
			return
		default:
			if healthCheck(ctx) {
				log.Info("SeedGen service is healthy")
				return
			}
			log.Warn("SeedGen service is not healthy, retrying...")
			time.Sleep(10 * time.Second)
		}
	}
}

func SeedGen(ctx context.Context, cpFolder string, harness_id string, config *cp.ProjectConfig) (string, error) {
	blockUntilHealthy(ctx)
	conn, err := grpc.NewClient("crs-seedgen:9001", grpc.WithTransportCredentials(insecure.NewCredentials()))
	if err != nil {
		log.Error("Failed to connect to SeedGen service", zap.Error(err))
		return "", err
	}
	defer conn.Close()

	client := NewSeedGenClient(conn)

	req := &SeedGenRequest{
		Cp:        cpFolder,
		HarnessId: harness_id,
	}
	res, err := client.GenerateSeeds(ctx, req)
	if err != nil {
		log.Error("Failed to generate seeds", zap.Error(err))
		return "", err
	}

	if success := res.GetSuccess(); !success {
		log.Error("Failed to generate seeds", zap.String("cp", cpFolder), zap.String("harness", harness_id))
		return "", fmt.Errorf("failed to generate seeds")
	} else {
		seed_path := res.GetSeedPath()
		log.Info("Seed generated", zap.String("cp", cpFolder), zap.String("harness", harness_id), zap.String("seed_path", seed_path))
		return seed_path, nil
	}
}
