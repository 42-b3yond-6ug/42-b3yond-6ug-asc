package fuzz

import (
	"context"
	"strings"

	"github.com/docker/docker/client"
	"go.uber.org/zap"
)

func getEntrypoint(ctx context.Context, image string) (string, error) {
	cli, err := client.NewClientWithOpts(client.FromEnv, client.WithAPIVersionNegotiation())
	if err != nil {
		log.Error("Error creating docker client", zap.Error(err))
		return "", err
	}
	defer cli.Close()

	inspect, _, err := cli.ImageInspectWithRaw(ctx, image)
	if err != nil {
		log.Error("Error inspecting image", zap.Error(err))
		return "", err
	}

	if len(inspect.Config.Entrypoint) == 0 {
		// no entrypoint, return empty string
		log.Info("No entrypoint found in image")
		return "", nil
	}

	return strings.Join(inspect.Config.Entrypoint, " "), nil

}
