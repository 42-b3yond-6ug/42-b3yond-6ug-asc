// db.go
package db

import (
	"BugBuster/Director/internal/logger"
	"fmt"
	"os"
	"time"

	"go.uber.org/zap"
	"gorm.io/driver/mysql"
	"gorm.io/gorm"
)

var DB *gorm.DB

var log = logger.Logger

func Init() error {
	dbName, found := os.LookupEnv("MYSQL_DATABASE")
	if !found {
		log.Fatal("MYSQL_DATABASE not found in environment")
		return fmt.Errorf("database name not found")
	}

	host, found := os.LookupEnv("MYDB_HOST")
	if !found {
		log.Fatal("MYDB_HOST not found in environment")
		return fmt.Errorf("database host not found")
	}

	user, found := os.LookupEnv("MYSQL_USER")
	if !found {
		log.Fatal("MYSQL_USER not found in environment")
		return fmt.Errorf("database user not found")
	}

	password, found := os.LookupEnv("MYSQL_PASSWORD")
	if !found {
		log.Fatal("MYSQL_PASSWORD not found in environment")
		return fmt.Errorf("database password not found")
	}

	dsn := fmt.Sprintf("%s:%s@tcp(%s)/%s?charset=utf8mb4&parseTime=True&loc=Local", user, password, host, dbName)

	var db *gorm.DB
	var err error

	// keep retrying to connect to database until successful
	retryInterval := 10 * time.Second
	for {
		db, err = gorm.Open(mysql.Open(dsn), &gorm.Config{})
		if err == nil {
			break
		}
		log.Warn("Failed to connect to database. Retrying...", zap.Error(err), zap.Duration("retry_interval", retryInterval))
		time.Sleep(retryInterval)
	}
	log.Info("Connected to database", zap.String("host", host), zap.String("database", dbName))
	DB = db
	return nil
}
