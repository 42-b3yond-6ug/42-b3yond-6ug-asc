package mock

import (
	"BugBuster/Director/internal/dao"
	"BugBuster/Director/internal/db"
	"BugBuster/Director/internal/logger"
	"BugBuster/Director/internal/utils"

	"go.uber.org/zap"
)

//! ONLY FOR TEST
// this module will insert test data into the database, so we won't require static analyis results to be present

var log = logger.Logger

func InsertMockDataForNginx() error {

	log.Info("Inserting mock data for nginx")

	// Copy /app/test/nginx-sa-results/* to /crs_scratch/static/output/nginx/slice/
	// This is required to run the tests successfully
	sourceDir := "/app/test/nginx-sa-results"
	destDir := "/crs_scratch/static/output/nginx/slice"
	if err := utils.CopyDirectory(sourceDir, destDir); err != nil {
		log.Error("Error copying directory", zap.Error(err))
		return err
	}

	log.Info("Copied mock data for nginx")

	// Insert mock data for nginx
	staticAnalysisDao := dao.NewStaticAnalysisDAO(db.DB)
	mockData := []dao.SUFT{
		{CPName: "nginx", HarnessID: "id_1", HarnessName: "pov_harness", CommitID: "d27b42ae87223a6717d9241cef8248361e21c149", SlicingResults: "/crs_scratch/static/output/nginx/slice/slice_d27b42ae87223a6717d9241cef8248361e21c149_id_1.txt"},
		{CPName: "nginx", HarnessID: "id_1", HarnessName: "pov_harness", CommitID: "a0eea216a2d1a654bb9ed61cf94acd4963e081f6", SlicingResults: "/crs_scratch/static/output/nginx/slice/slice_a0eea216a2d1a654bb9ed61cf94acd4963e081f6_id_1.txt"},
		{CPName: "nginx", HarnessID: "id_1", HarnessName: "pov_harness", CommitID: "ecb0492ca768e07b7967a6da404263a8d422cd24", SlicingResults: "/crs_scratch/static/output/nginx/slice/slice_ecb0492ca768e07b7967a6da404263a8d422cd24_id_1.txt"},
		{CPName: "nginx", HarnessID: "id_1", HarnessName: "pov_harness", CommitID: "54c9072ada8ec8ea0b5275a2c26ab3b71e0ee927", SlicingResults: "/crs_scratch/static/output/nginx/slice/slice_54c9072ada8ec8ea0b5275a2c26ab3b71e0ee927_id_1.txt"},
		{CPName: "nginx", HarnessID: "id_1", HarnessName: "pov_harness", CommitID: "3594843f7812416f1a1b02e7bca1abad67145726", SlicingResults: "/crs_scratch/static/output/nginx/slice/slice_3594843f7812416f1a1b02e7bca1abad67145726_id_1.txt"},
		{CPName: "nginx", HarnessID: "id_1", HarnessName: "pov_harness", CommitID: "61c4a2e713246b23716f987f3f47809df590908a", SlicingResults: "/crs_scratch/static/output/nginx/slice/slice_61c4a2e713246b23716f987f3f47809df590908a_id_1.txt"},
		{CPName: "nginx", HarnessID: "id_1", HarnessName: "pov_harness", CommitID: "8e2a8e613fe5b6f03cb8e0c27180a468671f03a8", SlicingResults: "/crs_scratch/static/output/nginx/slice/slice_8e2a8e613fe5b6f03cb8e0c27180a468671f03a8_id_1.txt"},
		{CPName: "nginx", HarnessID: "END", HarnessName: "END", CommitID: "END", SlicingResults: "END"},
	}

	for _, data := range mockData {
		err := staticAnalysisDao.Create(&data)
		if err != nil {
			log.Error("Error inserting mock data", zap.Error(err))
			return err
		}
	}

	log.Info("Mock data for nginx inserted successfully")

	return nil
}
