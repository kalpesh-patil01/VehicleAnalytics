#include <algorithm>
#include <cmath>
#include <cstring>
#include <vector>
#include "nvdsinfer_custom_impl.h"

extern "C" bool NvDsInferParseCustomYOLO(
    std::vector<NvDsInferLayerInfo> const& outputLayersInfo,
    NvDsInferNetworkInfo const& networkInfo,
    NvDsInferParseDetectionParams const& detectionParams,
    std::vector<NvDsInferObjectDetectionInfo>& objectList)
{
    if (outputLayersInfo.empty()) {
        return false;
    }

    const NvDsInferLayerInfo& layer = outputLayersInfo[0];
    const float* data = static_cast<const float*>(layer.buffer);
    if (!data) {
        return false;
    }

    // Standard [num_boxes, 6] format: [x1, y1, x2, y2, score, class_id]
    // Adjust stride and decoding logic to match your exported YOLO ONNX/TensorRT output shape.
    const unsigned int numClasses = detectionParams.numClassesConfigured;
    const unsigned int numDetections = layer.inferDims.numDims >= 2 ? layer.inferDims.d[0] : 0;
    const unsigned int stride = layer.inferDims.numDims >= 2 ? layer.inferDims.d[layer.inferDims.numDims - 1] : 6;

    if (numDetections == 0 || stride < 6) {
        return false;
    }

    for (unsigned int i = 0; i < numDetections; ++i) {
        const float* det = data + i * stride;
        float score = det[4];
        int classId = static_cast<int>(std::lround(det[5]));

        if (classId < 0 || static_cast<unsigned int>(classId) >= numClasses) {
            continue;
        }

        float threshold = detectionParams.perClassPreclusterThreshold[classId];
        if (score < threshold) {
            continue;
        }

        float x1 = std::clamp(det[0], 0.0f, static_cast<float>(networkInfo.width));
        float y1 = std::clamp(det[1], 0.0f, static_cast<float>(networkInfo.height));
        float x2 = std::clamp(det[2], 0.0f, static_cast<float>(networkInfo.width));
        float y2 = std::clamp(det[3], 0.0f, static_cast<float>(networkInfo.height));

        if (x2 <= x1 || y2 <= y1) {
            continue;
        }

        NvDsInferObjectDetectionInfo obj;
        obj.classId = classId;
        obj.detectionConfidence = score;
        obj.left = x1;
        obj.top = y1;
        obj.width = x2 - x1;
        obj.height = y2 - y1;
        objectList.push_back(obj);
    }

    return true;
}

CHECK_CUSTOM_PARSE_FUNC_PROTOTYPE(NvDsInferParseCustomYOLO);
