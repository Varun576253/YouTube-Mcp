"""Synthetic collision fixture for MCP client regression; no live calls or approval."""

from youtube_mcp import server

server.service.provider.data = server.service.provider.data[:4]
for video, letter in zip(server.service.provider.data, ["a", "b", "a", "c"]):
    video.channel_id = "UC" + letter * 22
    video.channel_title = "Shared display name"

server.main()
