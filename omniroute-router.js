#!/usr/bin/env node

/**
 * Omniroute Model Router for OpenClaw
 * Routes requests between different AI models intelligently
 */

const fs = require('fs');
const path = require('path');

class OmnirouteRouter {
    constructor() {
        this.models = [
            { name: '3.5-flash', type: 'free', context: 1000, priority: 1 },
            { name: 'xkiro/qwen/qwen3.8-max', type: 'free', context: 1000, priority: 3 },
            { name: 'xkiro/qwen/qwen3.7-max', type: 'free', context: 1000, priority: 2 },
            { name: 'zai-free/glm-4.5-flash', type: 'free', context: 131, priority: 4 }
        ];
        this.currentModel = 0;
    }

    /**
     * Analyze request and select best model
     */
    selectModel(request) {
        const complexity = this.analyzeComplexity(request);
        const length = request.length;
        
        // Simple routing logic
        if (length < 100 && complexity < 2) {
            return '3.5-flash'; // Simple requests
        } else if (complexity >= 3) {
            return 'xkiro/qwen/qwen3.8-max'; // Complex reasoning
        } else if (complexity >= 2) {
            return 'xkiro/qwen/qwen3.7-max'; // Medium complexity
        } else {
            return 'zai-free/glm-4.5-flash'; // Fallback
        }
    }

    /**
     * Analyze request complexity
     */
    analyzeComplexity(request) {
        let complexity = 0;
        
        // Check for technical terms
        const technicalTerms = [
            'quantum', 'algorithm', 'machine learning', 'neural network',
            'blockchain', 'cryptocurrency', 'artificial intelligence',
            'deep learning', 'programming', 'software', 'database'
        ];
        
        technicalTerms.forEach(term => {
            if (request.toLowerCase().includes(term)) {
                complexity++;
            }
        });

        // Check for question words (indicates reasoning)
        const questionWords = ['why', 'how', 'what', 'explain', 'describe', 'compare'];
        const hasQuestion = questionWords.some(word => 
            request.toLowerCase().includes(word)
        );
        
        if (hasQuestion) complexity++;

        // Check for length (longer = more complex)
        if (request.length > 200) complexity++;
        if (request.length > 500) complexity++;

        return complexity;
    }

    /**
     * Route a request to appropriate model
     */
    async routeRequest(request, options = {}) {
        const selectedModel = this.selectModel(request);
        
        console.log(`Routing request to: ${selectedModel}`);
        console.log(`Request complexity: ${this.analyzeComplexity(request)}`);
        console.log(`Request length: ${request.length} characters`);

        // Return routing information
        return {
            model: selectedModel,
            reasoning: this.getRoutingReasoning(request, selectedModel),
            alternatives: this.getAlternativeModels(request)
        };
    }

    /**
     * Get reasoning for model selection
     */
    getRoutingReasoning(request, selectedModel) {
        const complexity = this.analyzeComplexity(request);
        
        switch (selectedModel) {
            case '3.5-flash':
                return 'Simple request - using general purpose model';
            case 'xkiro/qwen/qwen3.8-max':
                return 'Complex reasoning request - using high-capability model';
            case 'xkiro/qwen/qwen3.7-max':
                return 'Medium complexity request - using balanced model';
            case 'zai-free/glm-4.5-flash':
                return 'Fallback request - using default model';
            default:
                return 'Using selected model';
        }
    }

    /**
     * Get alternative models for the request
     */
    getAlternativeModels(request) {
        return this.models
            .filter(model => model.name !== this.selectModel(request))
            .sort((a, b) => b.priority - a.priority)
            .map(model => model.name);
    }
}

// Export for use in OpenClaw
module.exports = OmnirouteRouter;

// CLI usage
if (require.main === module) {
    const router = new OmnirouteRouter();
    const request = process.argv[2] || 'Hello, how are you?';
    
    router.routeRequest(request).then(result => {
        console.log('\n=== Omniroute Routing Result ===');
        console.log(`Selected Model: ${result.model}`);
        console.log(`Reasoning: ${result.reasoning}`);
        console.log(`Alternatives: ${result.alternatives.join(', ')}`);
    }).catch(console.error);
}