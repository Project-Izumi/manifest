#include "LegacySensors.h"
#include <cassert>
#include <cstring>
int main() {
    sensor_t src;
    memset(&src, 0xa5, sizeof(src)); // Poison fields undefined in HAL 0.1.
    src.name = "legacy"; src.vendor = "test"; src.version = 1; src.handle = 7;
    src.type = SENSOR_TYPE_ACCELEROMETER; src.maxRange = 20; src.resolution = 0.1;
    src.power = 1; src.minDelay = 10000;
    auto dst = izumi::legacySensorInfo(src);
    assert(dst.handle == 7 && dst.minDelay == 10000);
    assert(dst.flags == SENSOR_FLAG_CONTINUOUS_MODE);
    assert(dst.fifoMaxEventCount == 0 && dst.fifoReservedEventCount == 0);
    assert(dst.maxDelay == 0 && !strcmp(dst.stringType, "") && !strcmp(dst.requiredPermission, ""));
    src.type = SENSOR_TYPE_PROXIMITY; src.minDelay = 0;
    dst = izumi::legacySensorInfo(src);
    assert(dst.flags == (SENSOR_FLAG_ON_CHANGE_MODE | SENSOR_FLAG_WAKE_UP));
    src.type = SENSOR_TYPE_LIGHT;
    dst = izumi::legacySensorInfo(src);
    assert(dst.flags == SENSOR_FLAG_ON_CHANGE_MODE);
    src.name = nullptr; src.vendor = nullptr;
    dst = izumi::legacySensorInfo(src);
    assert(!strcmp(dst.name, "") && !strcmp(dst.vendor, ""));
}
