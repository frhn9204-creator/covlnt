// AgentRouter daily logout/login flow at 7 PM IST
// This script documents the steps for the automation.
// Executed via browser tool actions in an agentTurn.

const FLOW = {
  url: "https://agentrouter.org",
  steps: [
    { action: "open", description: "Open agentrouter.org" },
    { action: "snapshot", description: "Check login state via snapshot" },
    { action: "act", kind: "click", ref: "user-dropdown", description: "Click github_227063 dropdown to open menu" },
    { action: "act", kind: "click", ref: "quit-menuitem", description: "Click Quit to log out" },
    { action: "act", kind: "click", ref: "github-login-button", description: "Click Continue with GitHub on login page" },
    { action: "tabs", description: "Check for new tab (GitHub OAuth callback)" },
    { action: "focus", description: "Focus the callback tab if it opened" },
    { action: "snapshot", description: "Confirm back on console page logged in as github_227063" }
  ]
};

console.log(JSON.stringify(FLOW, null, 2));
