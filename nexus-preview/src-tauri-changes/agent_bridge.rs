// nexus-preview/src-tauri-changes/agent_bridge.rs
// Proposed Rust backend module for NEXUS Tauri desktop app
// Connects NEXUS Agent Tab to OpenClaw gateway via A2A 1.0 JSON-RPC

use serde::{Deserialize, Serialize};
use reqwest::Client;
use std::error::Error;

const OPENCLAW_A2A_URL: &str = "http://127.0.0.1:18789/a2a/v1";

#[derive(Serialize)]
struct JsonRpcRequest<T> {
    jsonrpc: &'static str,
    id: String,
    method: &'static str,
    params: T,
}

#[derive(Serialize)]
struct MessagePayload {
    message: MessageDetails,
}

#[derive(Serialize)]
struct MessageDetails {
    #[serde(rename = "messageId")]
    message_id: String,
    role: &'static str,
    parts: Vec<TextPart>,
}

#[derive(Serialize)]
struct TextPart {
    text: String,
}

#[derive(Deserialize, Debug)]
pub struct JsonRpcResponse {
    pub result: Option<serde_json::Value>,
    pub error: Option<serde_json::Value>,
}

pub struct OpenClawAgentBridge {
    client: Client,
    auth_token: String,
}

impl OpenClawAgentBridge {
    pub fn new(auth_token: String) -> Self {
        Self {
            client: Client::new(),
            auth_token,
        }
    }

    /// Sends a task from NEXUS Agent Tab to OpenClaw Overseer
    pub async fn send_task(&self, task_prompt: &str) -> Result<String, Box<dyn Error>> {
        let request = JsonRpcRequest {
            jsonrpc: "2.0",
            id: format!("nexus-{}", uuid::Uuid::new_v4()),
            method: "SendMessage",
            params: MessagePayload {
                message: MessageDetails {
                    message_id: format!("msg-{}", uuid::Uuid::new_v4()),
                    role: "ROLE_USER",
                    parts: vec![TextPart {
                        text: task_prompt.to_string(),
                    }],
                },
            },
        };

        let response = self.client
            .post(OPENCLAW_A2A_URL)
            .bearer_auth(&self.auth_token)
            .json(&request)
            .send()
            .await?;

        let rpc_res: JsonRpcResponse = response.json().await?;

        if let Some(error) = rpc_res.error {
            return Err(format!("OpenClaw A2A Error: {:?}", error).into());
        }

        if let Some(result) = rpc_res.result {
            return Ok(result.to_string());
        }

        Ok("Task received by OpenClaw Overseer.".to_string())
    }
}
