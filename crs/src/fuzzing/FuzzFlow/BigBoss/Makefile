GOCMD = go
GOBUILD = $(GOCMD) build -buildvcs=false
GOCLEAN = $(GOCMD) clean
GOGET = $(GOCMD) get

BINARY_NAME = bigboss
BUILD_DIR = bin

all: deps build

deps:
	$(GOGET) ./...

build: bigboss

bigboss:
	$(GOBUILD) -o $(BUILD_DIR)/$(BINARY_NAME) ./cmd/bigboss

clean:
	$(GOCLEAN)
	rm -rf $(BUILD_DIR)