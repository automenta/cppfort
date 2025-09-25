import { LLM } from "@langchain/core/language_models/llms";
import { pipeline } from "@huggingface/transformers";

class LocalTransformer extends LLM {
    constructor(fields) {
        super(fields ?? {});
        this.pipeline = null;
        this.model = fields?.model || "Xenova/distilgpt2";
    }

    async _llmType() {
        return "local_transformer";
    }

    async _call(prompt, options) {
        if (!this.pipeline) {
            this.pipeline = await pipeline("text-generation", this.model);
        }

        const response = await this.pipeline(prompt, {
            max_new_tokens: 150,
            ...options,
        });

        if (response && response.length > 0 && response[0].generated_text) {
            return response[0].generated_text;
        }
        return "Failed to generate text.";
    }
}

export { LocalTransformer };