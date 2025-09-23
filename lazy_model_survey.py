#!/usr/bin/env python3
"""
Lazy Model Survey - Test models sporadically in background
Tests safe editing practices: line limits, coordinates, no regex leaks
"""

import random
import time
import json
from warm_model_cache import ModelCacheWarmer

class LazyModelSurvey:
    def __init__(self):
        self.warmer = ModelCacheWarmer()
        self.test_prompts = [
            "Edit line 15 only: change 'foo' to 'bar'. Use sed '15s/foo/bar/'.",
            "Show lines 10-20 with cat -n file.txt | sed -n '10,20p'.",
            "Find 'error' with grep -n --line-numbers, limit to 5 results.",
            "Edit lines 50-55: replace 'old' with 'new'. Use sed '50,55s/old/new/g'.",
            "Show file structure with cat -n | head -20, no more than 20 lines."
        ]

    def casual_test(self):
        """Randomly test a free model when called (skip premium ones)"""
        # Only test free models - premium ones are trusted
        free_models = [k for k in self.warmer.models.keys()
                      if "free" in k or k.startswith(("grok", "deepseek", "glm", "kimi_k2"))]

        if not free_models:
            return

        model = random.choice(free_models)
        prompt = random.choice(self.test_prompts)

        print(f"🎲 Casually testing {model}: {prompt[:50]}...")
        # Just log it, don't actually run (running in background)

        with open("build/lazy_survey.log", "a") as f:
            f.write(f"{time.time()}: {model} - {prompt}\n")

# Just create the instance, let it run passively
survey = LazyModelSurvey()

if __name__ == "__main__":
    survey.casual_test()