#!/usr/bin/env node

/**
 * Test LCEL Components in Node.js
 * Verifies that @langchain/core components are working properly
 */

const { RunnableParallel, RunnablePassthrough, RunnableLambda } = require('@langchain/core/runnables');
const { PromptTemplate } = require('@langchain/core/prompts');

async function testLCELComponents() {
  console.log('🧪 Testing LCEL components in Node.js...\n');

  try {
    // Test 1: Basic RunnableLambda
    console.log('1. Testing RunnableLambda...');
    const addOne = RunnableLambda.from((x) => x + 1);
    const result1 = await addOne.invoke(5);
    console.log(`   ✓ RunnableLambda: 5 + 1 = ${result1}`);

    // Test 2: RunnablePassthrough
    console.log('2. Testing RunnablePassthrough...');
    const passthrough = new RunnablePassthrough();
    const result2 = await passthrough.invoke({ message: 'hello', value: 42 });
    console.log(`   ✓ RunnablePassthrough: ${JSON.stringify(result2)}`);

    // Test 3: RunnableParallel
    console.log('3. Testing RunnableParallel...');
    const parallel = RunnableParallel.from({
      doubled: RunnableLambda.from((x) => x * 2),
      squared: RunnableLambda.from((x) => x * x),
      original: new RunnablePassthrough()
    });
    const result3 = await parallel.invoke(3);
    console.log(`   ✓ RunnableParallel: ${JSON.stringify(result3)}`);

    // Test 4: PromptTemplate
    console.log('4. Testing PromptTemplate...');
    const template = PromptTemplate.fromTemplate('Hello {name}, you are {age} years old!');
    const prompt = await template.invoke({ name: 'Alice', age: 30 });
    console.log(`   ✓ PromptTemplate: "${prompt}"`);

    console.log('\n🎉 All LCEL component tests passed!');
    console.log('✅ Pure Node.js LCEL implementation is ready');

    return { success: true };

  } catch (error) {
    console.error('❌ LCEL component test failed:', error.message);
    return { success: false, error: error.message };
  }
}

async function runTests() {
  console.log('🚀 Running LCEL component tests...\n');

  const lcelResult = await testLCELComponents();

  if (lcelResult.success) {
    console.log('\n✅ All tests passed! LCEL components are working.');
    process.exit(0);
  } else {
    console.log('\n❌ Some tests failed.');
    process.exit(1);
  }
}

if (require.main === module) {
  runTests().catch((error) => {
    console.error('Test runner failed:', error);
    process.exit(1);
  });
}