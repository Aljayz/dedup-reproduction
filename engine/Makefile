CXX = mpic++
CXXFLAGS = -O3 -pthread -std=c++11
LDFLAGS = -lssl -lcrypto

# Allow overriding the source file from the command line
SRC ?= dedup_engine-v2.3.0.cpp
TARGET = dedup_engine

all: $(TARGET)

$(TARGET): $(SRC)
	$(CXX) $(CXXFLAGS) -o $(TARGET) $(SRC) $(LDFLAGS)

clean:
	rm -f $(TARGET)
