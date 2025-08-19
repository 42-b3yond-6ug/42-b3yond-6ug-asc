package crafter

import (
	"BugBuster/BigBoss/internal/logger"
	context "context"
	"time"

	"go.uber.org/zap"
	"google.golang.org/grpc"
	"google.golang.org/grpc/credentials/insecure"
	"google.golang.org/grpc/health/grpc_health_v1"
)

var log = logger.Logger

func healthCheck(ctx context.Context) bool {
	conn, err := grpc.NewClient("crs-crafter:9002", grpc.WithTransportCredentials(insecure.NewCredentials()))
	if err != nil {
		log.Error("Failed to connect to Crafter service", zap.Error(err))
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
				log.Info("Crafter service is healthy")
				return
			}
			log.Warn("Crafter service is not healthy, retrying...")
			time.Sleep(10 * time.Second)
		}
	}
}

func Craft(ctx context.Context, cpFolder string) (map[string]map[string]string, error) {
	blockUntilHealthy(ctx)
	conn, err := grpc.NewClient("crs-crafter:9002", grpc.WithTransportCredentials(insecure.NewCredentials()))
	if err != nil {
		log.Error("Failed to connect to Crafter service", zap.Error(err))
		return nil, err
	}
	defer conn.Close()

	client := NewCrafterClient(conn)

	req := &CraftRequest{
		Cp: cpFolder,
	}
	res, err := client.Craft(ctx, req)
	if err != nil {
		log.Error("Failed to craft project", zap.Error(err))
		return nil, err
	}

	harness_results := res.GetHarnessResults()
	craft_results := make(map[string]map[string]string)
	for _, harness_result := range harness_results {
		binary := harness_result.GetHarnessBinary()
		fuzzing_artifact_root := harness_result.GetFuzzingArtifactRoot()
		craft_results[binary] = fuzzing_artifact_root
		log.Info("Harness result", zap.String("harness_binary", binary), zap.Any("fuzzers", fuzzing_artifact_root))
	}

	return craft_results, nil
}
