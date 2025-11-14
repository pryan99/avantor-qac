// Simple test script to verify highlighting logic
// Run with: node test-highlighting.js

/**
 * Highlights untyped portions of a suggestion based on user input.
 * Matches at word boundaries only (beginning of words or after whitespace).
 */
function highlightSuggestion(suggestion, userInput) {
  const suggestionLower = suggestion.toLowerCase();
  const userInputLower = userInput.toLowerCase().trim();

  if (!userInputLower) {
    return suggestion;
  }

  // Split into words
  const userWords = userInputLower.split(/\s+/);
  const suggestionWords = suggestion.split(/\s+/);

  let result = '';
  let userWordIndex = 0;
  let currentUserWord = userWords[userWordIndex];
  let isLastUserWord = userWordIndex === userWords.length - 1;

  for (let i = 0; i < suggestionWords.length; i++) {
    const suggestionWord = suggestionWords[i];
    const suggestionWordLower = suggestionWord.toLowerCase();

    // Add space before word (except first)
    if (i > 0) {
      result += ' ';
    }

    // Check if this suggestion word matches the current user word
    if (userWordIndex < userWords.length) {
      currentUserWord = userWords[userWordIndex];
      isLastUserWord = userWordIndex === userWords.length - 1;

      // Exact match for complete user words
      if (!isLastUserWord && suggestionWordLower === currentUserWord) {
        result += suggestionWord;
        userWordIndex++;
      }
      // Prefix match for the last user word
      else if (suggestionWordLower.startsWith(currentUserWord)) {
        const matchedPart = suggestionWord.substring(0, currentUserWord.length);
        const unmatchedPart = suggestionWord.substring(currentUserWord.length);
        result += matchedPart;
        if (unmatchedPart) {
          result += `<strong>${unmatchedPart}</strong>`;
        }
        userWordIndex++;
      }
      // No match - bold entire word
      else {
        result += `<strong>${suggestionWord}</strong>`;
      }
    }
    // All user words matched - bold remaining words
    else {
      result += `<strong>${suggestionWord}</strong>`;
    }
  }

  return result;
}

// Test cases
const tests = [
  {
    input: 'sod',
    suggestion: 'sodium chloride',
    expected: 'sod<strong>ium</strong> <strong>chloride</strong>'
  },
  {
    input: 'sod',
    suggestion: 'happy sodium',
    expected: '<strong>happy</strong> sod<strong>ium</strong>'
  },
  {
    input: 'sodium chl',
    suggestion: 'sodium chloride baby',
    expected: 'sodium chl<strong>oride</strong> <strong>baby</strong>'
  },
  {
    input: 'sodium',
    suggestion: 'sodium chloride',
    expected: 'sodium <strong>chloride</strong>'
  },
  {
    input: 'na',
    suggestion: 'sodium',
    expected: '<strong>sodium</strong>' // No match - "na" doesn't match "sodium" at start
  },
  {
    input: 'sod',
    suggestion: 'sodium',
    expected: 'sod<strong>ium</strong>'
  },
  {
    input: 'sodium chloride',
    suggestion: 'sodium chloride',
    expected: 'sodium chloride'
  }
];

console.log('Testing Highlighting Logic\n' + '='.repeat(50));

let passed = 0;
let failed = 0;

tests.forEach((test, index) => {
  const result = highlightSuggestion(test.suggestion, test.input);
  const success = result === test.expected;

  console.log(`\nTest ${index + 1}:`);
  console.log(`  Input:    "${test.input}"`);
  console.log(`  Suggestion: "${test.suggestion}"`);
  console.log(`  Expected: ${test.expected}`);
  console.log(`  Got:      ${result}`);
  console.log(`  Status:   ${success ? '✓ PASS' : '✗ FAIL'}`);

  if (success) {
    passed++;
  } else {
    failed++;
  }
});

console.log('\n' + '='.repeat(50));
console.log(`Results: ${passed} passed, ${failed} failed`);
console.log('='.repeat(50));

process.exit(failed > 0 ? 1 : 0);
