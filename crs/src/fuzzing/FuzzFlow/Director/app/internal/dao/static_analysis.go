package dao

import (
	"BugBuster/Director/internal/logger"
	"os"

	"go.uber.org/zap"
	"gorm.io/gorm"
)

var log = logger.Logger

type SUFT struct {
	ID             uint   `gorm:"primaryKey;autoIncrement;column:id"`
	CPName         string `gorm:"column:cp_name;type:varchar(255)"`
	HarnessID      string `gorm:"column:harness_id;type:varchar(255)"`
	HarnessName    string `gorm:"column:harness_name;type:varchar(255)"`
	CommitID       string `gorm:"column:commit_id;type:varchar(255)"`
	SlicingResults string `gorm:"column:slicing_results;type:varchar(4096)"`
}

func (SUFT) TableName() string {
	return "SUFT"
}

type StaticAnalysisDAO struct {
	db *gorm.DB
}

func NewStaticAnalysisDAO(db *gorm.DB) *StaticAnalysisDAO {
	return &StaticAnalysisDAO{db: db}
}

func (dao *StaticAnalysisDAO) Create(suft *SUFT) error {
	return dao.db.Create(suft).Error
}

func (dao *StaticAnalysisDAO) GetSlices(cpName string, harnessID string) ([]string, error) {
	var sufts []*SUFT
	err := dao.db.Where("cp_name = ? AND harness_id = ?", cpName, harnessID).Find(&sufts).Error
	if err != nil {
		return nil, err
	}

	var slices []string
	for _, suft := range sufts {
		// first, check if the slicing results really exist
		if _, err := os.Stat(suft.SlicingResults); err != nil {
			log.Warn("Slicing results file not found", zap.String("file", suft.SlicingResults), zap.Error(err))
			continue
		}
		// if so, append the path to the slices
		slices = append(slices, suft.SlicingResults)
	}
	return slices, nil
}

func (dao *StaticAnalysisDAO) IsFinished(cpName string) (bool, error) {
	var suft SUFT
	err := dao.db.Where("cp_name = ? AND slicing_results = ?", cpName, "END").First(&suft).Error
	if err != nil {
		if err == gorm.ErrRecordNotFound {
			return false, nil
		}
		// database error
		return false, err
	}
	return true, nil
}
