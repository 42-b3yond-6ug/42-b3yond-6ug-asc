GOCMD = go
GOBUILD = $(GOCMD) build -buildvcs=false
GOCLEAN = $(GOCMD) clean
GOGET = $(GOCMD) get

BINARY_NAME = crafter
BUILD_DIR = bin

all: deps build

deps:
	$(GOGET) ./...

build: crafter

crafter:
	$(GOBUILD) -o $(BUILD_DIR)/$(BINARY_NAME) ./cmd/crafter

clean:
	$(GOCLEAN)
	rm -rf $(BUILD_DIR)