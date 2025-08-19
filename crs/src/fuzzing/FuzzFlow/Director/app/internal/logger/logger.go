package logger

import (
	"os"
	"time"

	"go.uber.org/zap"
	"go.uber.org/zap/zapcore"
)

// enum for log config: console, file, both
type LogConfig int

const (
	Console LogConfig = iota
	File
	Both
	None
)

var Logger *zap.Logger
var StartTime time.Time

func init() {
	StartTime = time.Now()

	level := zap.InfoLevel
	switch os.Getenv("LOG_LEVEL") {
	case "WARN":
		level = zap.WarnLevel
	case "INFO":
		level = zap.InfoLevel
	case "DEBUG":
		level = zap.DebugLevel
	}

	logConfig := Both

	// file mode
	file, err := os.OpenFile("director.log", os.O_APPEND|os.O_CREATE|os.O_WRONLY, 0666)
	if err != nil {
		if logConfig == Both {
			logConfig = Console
		} else if logConfig == File {
			logConfig = None
		}
	}

	// Console encoder configuration
	consoleEncoderConfig := zap.NewDevelopmentEncoderConfig()
	consoleEncoderConfig.EncodeLevel = zapcore.CapitalColorLevelEncoder
	consoleEncoder := zapcore.NewConsoleEncoder(consoleEncoderConfig)

	// File encoder configuration
	fileEncoderConfig := zap.NewProductionEncoderConfig()
	fileEncoderConfig.EncodeLevel = zapcore.CapitalLevelEncoder
	fileEncoder := zapcore.NewJSONEncoder(fileEncoderConfig)

	switch logConfig {
	case Console:
		core := zapcore.NewCore(consoleEncoder, zapcore.Lock(os.Stdout), level)
		Logger = zap.New(core, zap.AddStacktrace(zapcore.ErrorLevel))
	case File:
		core := zapcore.NewCore(fileEncoder, zapcore.Lock(file), level)
		Logger = zap.New(core, zap.AddStacktrace(zapcore.ErrorLevel))
	case Both:
		core := zapcore.NewTee(
			zapcore.NewCore(consoleEncoder, zapcore.Lock(os.Stdout), level),
			zapcore.NewCore(fileEncoder, zapcore.Lock(file), level),
		)
		Logger = zap.New(core, zap.AddStacktrace(zapcore.ErrorLevel))
	case None:
		panic("Cannot create log file")
	}
}
