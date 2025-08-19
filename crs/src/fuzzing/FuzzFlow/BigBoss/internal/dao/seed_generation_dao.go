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

func (dao *SeedGenerationDAO) Create(seedGen *SeedGeneration) error {
	return dao.db.Create(seedGen).Error
}

func (dao *SeedGenerationDAO) GetByID(id uint) (*SeedGeneration, error) {
	var seedGen SeedGeneration
	err := dao.db.First(&seedGen, id).Error
	if err != nil {
		return nil, err
	}
	return &seedGen, nil
}

func (dao *SeedGenerationDAO) Get(cp_name string, harness_id string) (*SeedGeneration, error) {
	var seedGen SeedGeneration
	err := dao.db.Where("cp_name = ? AND harness_id = ?", cp_name, harness_id).First(&seedGen).Error
	if err != nil {
		return nil, err
	}
	return &seedGen, nil
}

func (dao *SeedGenerationDAO) Update(seedGen *SeedGeneration) error {
	return dao.db.Save(seedGen).Error
}
