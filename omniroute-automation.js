#!/usr/bin/env node

/**
 * Omniroute Automation for OpenClaw
 * Demonstrates model routing using OpenClaw's automation system
 */

const OmnirouteRouter = require('./omniroute-router');

/**
 * Create omniroute automation job
 */
function createOmnirouteAutomation() {
    return {
        schedule: {
            kind: "every",
            everyMs: 60000 // Run every minute to demonstrate routing
        },
        payload: {
            kind: "agentTurn",
            message: `Omniroute Demo: Testing model routing capabilities. 
            Current time: ${new Date().toISOString()}
            
            This automation demonstrates how omniroute can intelligently route requests between different AI models based on complexity and requirements.
            
            Available models:
            - 3.5-flash (free, 1000k context)
            - qwen3.7-max (free, 1000k context) 
            - qwen3.8-max (free, 1000k context)
            - glm-4.5-flash (free, 131k context, fallback)
            
            The router analyzes each request and selects the most appropriate model based on complexity, length, and type of request.`
        },
        id: "omniroute-demo"
    };
}

/**
 * Test omniroute with different request types
 */
async function testOmniroute() {
    const router = new OmnirouteRouter();
    
    // Test cases
    const testRequests = [
        "Hello, how are you?",
        "Explain quantum computing in simple terms",
        "Write a short poem about nature",
        "What is the difference between machine learning and deep learning?",
        "Can you help me debug this JavaScript code?",
        "Summarize the history of artificial intelligence"
    ];
    
    console.log("=== Omniroute Test Results ===\n");
    
    for (const request of testRequests) {
        const result = await router.routeRequest(request);
        console.log(`Request: "${request}"`);
        console.log(`Selected: ${result.model}`);
        console.log(`Reasoning: ${result.reasoning}`);
        console.log(`Alternatives: ${result.alternatives.join(', ')}\n`);
    }
}

/**
 * Interactive omniroute command
 */
function interactiveOmniroute() {
    const readline = require('readline');
    const rl = readline.createInterface({
        input: process.stdin,
        output: process.stdout
    });
    
    const router = new OmnirouteRouter();
    
    console.log("=== Omniroute Interactive Mode ===");
    console.log("Enter your request (or 'quit' to exit):");
    
    rl.on('line', async (input) => {
        if (input.toLowerCase() === 'quit') {
            rl.close();
            return;
        }
        
        try {
            const result = await router.routeRequest(input);
            console.log("\n=== Routing Result ===");
            console.log(`Selected Model: ${result.model}`);
            console.log(`Reasoning: ${result.reasoning}`);
            console.log(`Alternative Models: ${result.alternatives.join(', ')}\n`);
        } catch (error) {
            console.error("Error:", error.message);
        }
        
        console.log("Enter your next request (or 'quit' to exit):");
    });
}

// Export functions for OpenClaw integration
module.exports = {
    createOmnirouteAutomation,
    testOmniroute,
    interactiveOmniroute
};

// CLI usage
if (require.main === module) {
    if (process.argv.includes('--test')) {
        testOmniroute();
    } else if (process.argv.includes('--interactive')) {
        interactiveOmniroute();
    } else {
        console.log("Usage:");
        console.log("  node omniroute-automation.js --test     # Run tests");
        console.log("  node omniroute-automation.js --interactive  # Interactive mode");
        console.log("  node omniroute-automation.js           # Show this help");
    }
}