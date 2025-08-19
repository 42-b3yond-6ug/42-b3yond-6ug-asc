package aixcc

import (
	"log"
	"os"
)

var (
	DockerHost           string
	AixccLitellmHostname string
	AixccApiHostname     string
	AixccCpRoot          string
	AixccCrsScratchSpace string
	LitellmKey           string
)

func getEnv(key string) string {
	value, exists := os.LookupEnv(key)
	if exists {
		return value
	}
	log.Fatal("Environment variable not set: ", key)
	return ""
}

func init() {
	DockerHost = getEnv("REAL_DIND_HOST")
	AixccLitellmHostname = getEnv("AIXCC_LITELLM_HOSTNAME")
	AixccApiHostname = getEnv("AIXCC_API_HOSTNAME")
	AixccCpRoot = getEnv("AIXCC_CP_ROOT")
	AixccCrsScratchSpace = getEnv("AIXCC_CRS_SCRATCH_SPACE")
	LitellmKey = getEnv("LITELLM_KEY")
}
