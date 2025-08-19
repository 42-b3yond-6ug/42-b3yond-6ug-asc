// seed_generation_dao.go
package dao

import (
	"gorm.io/gorm"
)

type SeedGeneration struct {
	ID        uint   `gorm:"primaryKey"`
	CpName    string `gorm:"column:cp_name;type:varchar(255)"`
	HarnessID string `gorm:"column:harness_id;type:varchar(255)"`
	Status    int    `gorm:"column:status;default:0"`
	SeedPath  string `gorm:"column:seed_path;type:varchar(255)"`
}

func (SeedGeneration) TableName() string {
	return "seed_generation"
}

type SeedGenerationDAO struct {
	db *gorm.DB
}

func NewSeedGenerationDAO(db *gorm.DB) *SeedGenerationDAO {
	return &SeedGenerationDAO{db: db}
}

func (dao *SeedGenerationDAO) Get(cpName string, harnessId string) (string, error) {
	var seedGen SeedGeneration
	err := dao.db.Where("cp_name = ? AND harness_id = ?", cpName, harnessId).First(&seedGen).Error
	if err != nil {
		if err == gorm.ErrRecordNotFound {
			return "", nil
		}
		// Database error
		return "", err
	}

	// found the seed generation result
	if seedGen.Status == 0 {
		// still generating
		return "", nil
	} else if seedGen.Status == 1 {
		// finished
		return seedGen.SeedPath, nil
	} else {
		// error
		return "", nil
	}
}
