# 偏门知识志 MCP 容器镜像（stdio）
#
# 用途：给外部 MCP 客户端一个**真正可移植**的安装命令。
#   docker run -i --rm ghcr.io/feng20100326/obscure-knowledge-mcp:latest
#
# 为什么需要它（12-29 记录）：
#   我们无法发布 npm 包（本机 npm 注册被 Datadome 按出口 IP 判为机器人拦下），
#   本机也没有 Docker（无法在本地构建/推送镜像）。
#   而多个目录站（grok-build.directory、mcpHQ 等）要求安装命令必须是
#   npx / uvx / bunx / pnpx / pipx / docker 这类**包运行器**，
#   否则只能走人工复核。有了这个镜像，install 命令就是真实可用的。
#
# 镜像里只有 MCP 服务器本体（mcp/）：它是一个 stdio 客户端，
# 数据全部走公开 HTTPS 端点，不需要凭证、不读本地文件、不开端口。

FROM node:22-alpine

WORKDIR /app

# 只拷 MCP 服务器本体；它零运行时依赖（仅用 node 内置 fetch / readline）
COPY mcp/ /app/mcp/

ENV NODE_ENV=production

ENTRYPOINT ["node", "/app/mcp/server.mjs"]
