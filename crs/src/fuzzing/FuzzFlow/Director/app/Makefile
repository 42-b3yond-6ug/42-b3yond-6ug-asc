GOCMD = go
GOBUILD = $(GOCMD) build -buildvcs=false
GOCLEAN = $(GOCMD) clean
GOGET = $(GOCMD) get

BINARY_NAME = director
BUILD_DIR = bin

all: deps build

deps:
	$(GOGET) ./...

build: director

director:
	$(GOBUILD) -o $(BUILD_DIR)/$(BINARY_NAME) ./cmd/director

clean:
	$(GOCLEAN)
	rm -rf $(BUILD_DIR)