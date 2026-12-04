CUDA_VER ?= 12.8

CC = g++

DEEPSTREAM_PATH = /opt/nvidia/deepstream/deepstream

TARGET = libnvdsparsebbox_yolo.so

SOURCE = nvdsparsebbox_yolo.cpp

CFLAGS = -Wall -Wextra -O2 -fPIC

INCLUDES = \
    -I$(DEEPSTREAM_PATH)/sources/includes

LIBS = \
    -L/usr/local/cuda/lib64 \
    -lcudart

all: $(TARGET)

$(TARGET): $(SOURCE)
	$(CC) $(CFLAGS) -shared \
	$(INCLUDES) \
	$(SOURCE) \
	-o $(TARGET) \
	$(LIBS)

clean:
	rm -f $(TARGET)
