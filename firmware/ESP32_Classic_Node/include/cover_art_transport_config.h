#pragma once

#include <stdint.h>

namespace CoverArtTransport {

// AlbumArtChunk payload layout: 2-byte transfer ID + 4-byte byte offset + data.
// This reduces the number of frames processed by the S3 receiver while leaving
// enough UART time between frames at 115200 baud.
constexpr uint16_t CHUNK_HEADER_BYTES = 6;
constexpr uint16_t CHUNK_DATA_BYTES = 224;
constexpr uint32_t CHUNK_INTERVAL_MS = 26;
constexpr uint32_t TRANSFER_TIMEOUT_MS = 30000;

} // namespace CoverArtTransport
