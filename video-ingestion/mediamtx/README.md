# MediaMTX – Video Streaming Server

## Overview

MediaMTX is an open-source media server used in the Vehicle Analytics project to receive, manage, and distribute video streams.

It acts as the video streaming layer between video sources, the Python-based vehicle detection pipeline, and the React dashboard.

## Role in Vehicle Analytics

MediaMTX is used to:

- Receive video streams through RTSP.
- Make streams available through HLS for browser-based playback.
- Distribute video streams to supported clients.
- Support real-time video streaming and monitoring.

## Streaming Protocols

The current configuration enables the following protocols:

| Protocol | Port | Purpose |
|---|---:|---|
| RTSP | 8554 | Receive and read video streams |
| RTMP | 1935 | RTMP video streaming |
| HLS | 8888 | Browser-based video playback |
| WebRTC | 8889 | Real-time browser streaming |
| SRT | 8890 | Low-latency video transport |
| MoQ | 8892, 8893 | Media over QUIC streaming |

## Configuration Details

The server configuration is maintained in `mediamtx.yml`.

Important settings include:

- RTSP and HLS streaming enabled.
- WebRTC, RTMP, SRT and MoQ enabled.
- HLS configured with the Low-Latency variant.
- RTSP listener configured on port `8554`.
- HLS HTTP listener configured on port `8888`.
- Default stream source configured as `publisher`.
- `all_others` path configuration used for unmatched stream paths.

## Stream URLs

For a stream published with the path name `traffic`, the following URLs can be used:

**RTSP Stream**
```text
rtsp://localhost:8554/traffic
```

**HLS Stream**
```text
http://localhost:8888/traffic/index.m3u8
```

The URLs are available only when a publisher is actively publishing to the `traffic` path and the server is running.

## Installation and Setup

1. Download the MediaMTX distribution for your operating system.
2. Extract the downloaded archive.
3. Use the `mediamtx.yml` configuration provided in this project.
4. Open a terminal in the extracted MediaMTX directory.
5. Start the server:

```bash
./mediamtx
```

On Windows, run:

```powershell
.\mediamtx.exe
```

## Integration with Vehicle Analytics

The MediaMTX server supports the video streaming part of the Vehicle Analytics architecture.

```text
Video Source
     |
     v
 MediaMTX Server
     |
     |---- RTSP ----> Python / OpenCV Processing
     |
     |---- HLS -----> React Dashboard
```

The Python processing pipeline uses the RTSP stream for vehicle detection and tracking. The React dashboard can use the HLS stream for video playback.

## Repository Structure

```text
video-ingestion/
└── mediamtx/
    └── README.md
```

The MediaMTX executable and distribution files are not included in this repository. Only project-specific documentation is maintained here.

## Official Project

MediaMTX is an open-source project. Download the appropriate release for your operating system from its official GitHub repository.
