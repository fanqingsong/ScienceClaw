/**
 * Sandbox URL utilities.
 *
 * The sandbox container exposes port 8080 on the Compose network.
 * Browser traffic reaches it only through the authenticated frontend `/sandbox` proxy.
 */

export function getSandboxBaseUrl(): string {
  return `${window.location.origin}/sandbox`;
}

export function getSandboxVncUrl(): string {
  return `${getSandboxBaseUrl()}/vnc/index.html?autoconnect=true&resize=scale&view_only=true`;
}

export function getSandboxTerminalWsUrl(): string {
  const proto = window.location.protocol === 'https:' ? 'wss:' : 'ws:';
  return `${proto}//${window.location.host}/sandbox/v1/shell/ws`;
}

export function getSandboxVncWsUrl(): string {
  const proto = window.location.protocol === 'https:' ? 'wss:' : 'ws:';
  return `${proto}//${window.location.host}/sandbox/vnc/websockify`;
}

export function getSandboxScreenshotUrl(): string {
  return `${getSandboxBaseUrl()}/vnc/screenshot`;
}

export type SandboxPreviewMode = 'terminal' | 'browser' | 'none';

/**
 * Tools that trigger the terminal preview panel.
 * Includes both deepagents built-in tools and legacy sandbox tool names.
 */
const TERMINAL_TOOLS = new Set([
  // deepagents built-in
  'execute',
  // legacy MCP sandbox (kept for backward compatibility)
  'sandbox_execute_bash',
  'sandbox_execute_code',
  'sandbox_file_operations',
  'sandbox_str_replace_editor',
  'sandbox_get_context',
  'sandbox_get_packages',
  'sandbox_convert_to_markdown',
  'sandbox_exec',
]);

/**
 * Tools that trigger the browser preview panel.
 */
const BROWSER_TOOLS = new Set([
  'sandbox_get_browser_info',
  'sandbox_browser_screenshot',
  'sandbox_browser_execute_action',
]);

/**
 * Determine the preview mode for a given tool function name.
 * When isSandboxProxy is true, the tool executes in the sandbox via a proxy,
 * so it should always trigger the terminal preview.
 */
export function getPreviewMode(toolFunction: string, isSandboxProxy = false): SandboxPreviewMode {
  if (!toolFunction) return 'none';
  if (isSandboxProxy) return 'terminal';
  if (TERMINAL_TOOLS.has(toolFunction)) return 'terminal';
  if (BROWSER_TOOLS.has(toolFunction)) return 'browser';
  if (toolFunction.startsWith('terminal_')) return 'terminal';
  if (toolFunction.startsWith('browser_')) return 'browser';
  if (toolFunction.startsWith('sandbox_')) return 'terminal';
  return 'none';
}
