GOCMD = go
GOBUILD = $(GOCMD) build -buildvcs=false
GOCLEAN = $(GOCMD) clean
GOGET = $(GOCMD) get

BINARY_NAME = badass
BUILD_DIR = bin

all: deps build

deps:
	$(GOGET) ./...

build: badass

badass:
	$(GOBUILD) -o $(BUILD_DIR)/$(BINARY_NAME) ./cmd/badass

clean:
	$(GOCLEAN)
	rm -rf $(BUILD_DIR)