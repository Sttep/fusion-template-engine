"""
Captura frames exactos de un timeline de Resolve a disco usando timeline_frame.capture del MCP
davinci-resolve (via stdio, sin pasar las imagenes por el contexto del agente).

Uso (Windows, con el python del venv del MCP):
  %LOCALAPPDATA%\\davinci-resolve-mcp\\venv\\Scripts\\python.exe capture_frames.py <timeline> <f_ini> <f_fin> <dir_salida> [max_width]
Los frames son locales (0 = primer frame del timeline) y se guardan como fNNN.png.
Resolve debe estar en la pagina Edit o Color: en Deliver, ExportCurrentFrameAsStill devuelve False.
"""
import asyncio, base64, json, os, sys
from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client

ROOT = os.path.expandvars(r"%LOCALAPPDATA%\davinci-resolve-mcp")
SCRIPTING = r"C:\ProgramData\Blackmagic Design\DaVinci Resolve\Support\Developer\Scripting"
FFMPEG_DIR = os.path.expandvars(r"%USERPROFILE%\Tools\ffmpeg\bin")
FPS = 30

async def main(timeline, f0, f1, out_dir, max_width):
    env = dict(os.environ)
    env.update({"RESOLVE_SCRIPT_API": SCRIPTING,
                "RESOLVE_SCRIPT_LIB": r"C:\Program Files\Blackmagic Design\DaVinci Resolve\fusionscript.dll",
                "PYTHONPATH": SCRIPTING + r"\Modules",
                "PYTHONHOME": os.path.expandvars(r"%LOCALAPPDATA%\Programs\Python\Python312"),
                "PATH": FFMPEG_DIR + os.pathsep + env.get("PATH", "")})
    os.makedirs(out_dir, exist_ok=True)
    params = StdioServerParameters(command=ROOT + r"\venv\Scripts\python.exe", args=[ROOT + r"\src\server.py"], env=env)
    async with stdio_client(params) as (r, w):
        async with ClientSession(r, w) as s:
            await s.initialize()
            ok = 0
            for f in range(f0, f1 + 1):
                tc = "01:00:%02d:%02d" % (f // FPS, f % FPS)
                p = {"timeline_name": timeline, "timecode": tc, "format": "png"}
                if max_width:
                    p["max_width"] = max_width
                res = await s.call_tool("timeline_frame", {"action": "capture", "params": p})
                img = [c for c in res.content if c.type == "image"]
                if res.isError or not img:
                    print(f"f{f:03d} ERROR:", " ".join(c.text[:300] for c in res.content if c.type == "text")); continue
                open(os.path.join(out_dir, f"f{f:03d}.png"), "wb").write(base64.b64decode(img[0].data)); ok += 1
                warn = [c.text for c in res.content if c.type == "text" and "warnings" in c.text]
                if warn:
                    print(f"f{f:03d} aviso:", warn[0][:300])
            print(f"{ok}/{f1 - f0 + 1} frames -> {out_dir}")

if __name__ == "__main__":
    asyncio.run(main(sys.argv[1], int(sys.argv[2]), int(sys.argv[3]), sys.argv[4], int(sys.argv[5]) if len(sys.argv) > 5 else None))
