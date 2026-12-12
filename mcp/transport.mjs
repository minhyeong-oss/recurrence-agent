import { readFile } from "node:fs/promises";
import { fileURLToPath } from "node:url";
import { Client } from "@modelcontextprotocol/sdk/client/index.js";
import { StdioClientTransport } from "@modelcontextprotocol/sdk/client/stdio.js";
export const local = name => fileURLToPath(new URL(name, import.meta.url));
export const source = JSON.parse(await readFile(local("./sources.json")));
const settings = JSON.parse(await readFile(local("../.kiro/settings/mcp.json")));
const proxy = JSON.parse(await readFile(local("./node_modules/mcp-remote/package.json"))).bin["mcp-remote"];

export async function readTool(args, candidates, input, extraEnv) {
  const client = new Client({ name: "lease-source-check", version: "1.0.0" });
  const transport = new StdioClientTransport({ command: process.execPath, args, stderr: "inherit",
    env: Object.fromEntries(Object.entries(process.env).filter(([key]) =>
      ["PATH", "HOME", "USERPROFILE", "LOCALAPPDATA", "APPDATA", "SystemRoot", "SYSTEMROOT",
        "TMP", "TEMP", "TMPDIR", "XDG_CONFIG_HOME", "LANG", ...extraEnv].includes(key))) });
  try {
    await client.connect(transport, { timeout: 300000 });
    let cursor, name;
    do {
      const page = await client.listTools({ cursor });
      name = candidates.find(candidate => page.tools.some(tool => tool.name === candidate));
      cursor = page.nextCursor;
    } while (!name && cursor);
    if (!name) throw Error("MCP 도구를 찾을 수 없습니다. " + candidates.join(", "));
    const result = await client.callTool({ name, arguments: input });
    const text = result.content.filter(block => block.type === "text").map(block => block.text).join("\n");
    if (result.isError || !text) throw Error(text || "비어 있는 MCP 응답");
    return text;
  } finally {
    await client.close();
  }
}

export function notionTool(names, args) {
  return readTool([local("./node_modules/mcp-remote/" + proxy), settings.mcpServers.notion.url,
    "--auth-timeout", "240"], names, args, ["MCP_REMOTE_CONFIG_DIR"]);
}
