// fuzz_result.go
package dao

import (
	"gorm.io/gorm"
)

type FuzzResult struct {
	ID              uint   `gorm:"primaryKey"`
	CpName          string `gorm:"column:cp_name;type:varchar(255)"`
	HarnessID       string `gorm:"column:harness_id;type:varchar(255)"`
	PathToCrash     string `gorm:"column:path_to_crash;type:varchar(255)"`
	SanitizerReport string `gorm:"column:sanitizer_report;type:text"`
}

func (FuzzResult) TableName() string {
	return "fuzz_result"
}

type FuzzResultDAO struct {
	db *gorm.DB
}

func NewFuzzResultDAO(db *gorm.DB) *FuzzResultDAO {
	return &FuzzResultDAO{db: db}
}

func (dao *FuzzResultDAO) Create(fuzzResult *FuzzResult) error {
	return dao.db.Create(fuzzResult).Error
}

func (dao *FuzzResultDAO) GetByID(id uint) (*FuzzResult, error) {
	var fuzzResult FuzzResult
	err := dao.db.First(&fuzzResult, id).Error
	if err != nil {
		return nil, err
	}
	return &fuzzResult, nil
}

func (dao *FuzzResultDAO) Get(cp_name string, harness_id string) (*FuzzResult, error) {
	var fuzzResult FuzzResult
	err := dao.db.Where("cp_name = ? AND harness_id = ?", cp_name, harness_id).First(&fuzzResult).Error
	if err != nil {
		return nil, err
	}
	return &fuzzResult, nil
}

func (dao *FuzzResultDAO) Update(fuzzResult *FuzzResult) error {
	return dao.db.Save(fuzzResult).Error
}
