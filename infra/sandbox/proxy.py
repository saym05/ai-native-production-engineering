"""Egress proxy for the sandbox: HTTPS CONNECT to an allow list, everything else refused."""

import asyncio
import os

ALLOWED = set(os.environ.get("PROXY_ALLOW", "api.anthropic.com:443").split(","))


async def pipe(reader: asyncio.StreamReader, writer: asyncio.StreamWriter) -> None:
    try:
        while data := await reader.read(65536):
            writer.write(data)
            await writer.drain()
    except OSError:
        pass
    finally:
        writer.close()


async def handle(reader: asyncio.StreamReader, writer: asyncio.StreamWriter) -> None:
    try:
        head = await asyncio.wait_for(reader.readuntil(b"\r\n\r\n"), 20)
        method, target, _ = head.split(b"\r\n", 1)[0].decode("latin-1").split(" ", 2)
        if method != "CONNECT" or target not in ALLOWED:
            print(f"refused {method} {target}", flush=True)
            writer.write(b"HTTP/1.1 403 Forbidden\r\nContent-Length: 0\r\n\r\n")
            await writer.drain()
            writer.close()
            return
        host, port = target.rsplit(":", 1)
        up_reader, up_writer = await asyncio.open_connection(host, int(port))
        writer.write(b"HTTP/1.1 200 Connection established\r\n\r\n")
        await asyncio.gather(pipe(reader, up_writer), pipe(up_reader, writer))
    except (OSError, ValueError, asyncio.IncompleteReadError, TimeoutError):
        writer.close()


async def main() -> None:
    server = await asyncio.start_server(handle, "0.0.0.0", 3128)  # noqa: S104  container only
    print(f"proxy allows {sorted(ALLOWED)}", flush=True)
    async with server:
        await server.serve_forever()


if __name__ == "__main__":
    asyncio.run(main())
