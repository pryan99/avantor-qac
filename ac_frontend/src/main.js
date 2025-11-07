import './style.css'

// =============================================================================
// CONFIGURATION
// =============================================================================
const CONFIG = {
  MIN_CHARS: 2,              // Minimum characters before search triggers
  DEBOUNCE_MS: 50,           // Milliseconds to wait after typing stops
  MAX_RESULTS: 10,           // Maximum suggestions to display
  SOLR_ENDPOINT: '/solr/queries/select',
  SOLR_FIELD: 'query_ac',    // Field to query in Solr
  RESPONSE_FIELD: 'query',   // Field containing suggestion text in response
  AVANTOR_SERP: 'https://www.avantorsciences.com/us/en/search/',
  WINDOW_NAME: 'avantorSERP'
};

// =============================================================================
// STATE
// =============================================================================
let debounceTimeout = null;
let activeIndex = -1;      // Currently selected suggestion via keyboard
let currentSuggestions = []; // Store current suggestions for keyboard nav

// =============================================================================
// DOM ELEMENTS
// =============================================================================
const searchInput = document.getElementById('search-input');
const dropdown = document.getElementById('dropdown');

// =============================================================================
// HIGHLIGHTING LOGIC
// =============================================================================

/**
 * Highlights untyped portions of a suggestion based on user input.
 * Matches at word boundaries only (beginning of words or after whitespace).
 *
 * Logic:
 * 1. Split both user input and suggestion into words
 * 2. Match user input words sequentially with suggestion words
 * 3. For last user word, do prefix matching on suggestion words
 * 4. Bold all unmatched portions
 *
 * Examples:
 * - User: "sod", Suggestion: "sodium chloride" -> "sod<b>ium chloride</b>"
 * - User: "sod", Suggestion: "happy sodium" -> "<b>happy</b> sod<b>ium</b>"
 * - User: "sodium chl", Suggestion: "sodium chloride baby" -> "sodium chl<b>oride baby</b>"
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

// =============================================================================
// SOLR INTEGRATION
// =============================================================================

/**
 * Fetches autocomplete suggestions from Solr
 * @param {string} query - The search query
 * @returns {Promise<string[]>} Array of suggestions
 */
async function fetchSuggestions(query) {
  try {
    const params = new URLSearchParams({
      q: `${CONFIG.SOLR_FIELD}:${query}`,
      rows: CONFIG.MAX_RESULTS,
      sort: 'count desc',
      wt: 'json'
    });

    const response = await fetch(`${CONFIG.SOLR_ENDPOINT}?${params}`);

    if (!response.ok) {
      throw new Error(`HTTP error! status: ${response.status}`);
    }

    const data = await response.json();

    // Extract suggestions from Solr response
    if (data.response && data.response.docs) {
      return data.response.docs
        .map(doc => {
          const field = doc[CONFIG.RESPONSE_FIELD];
          // Handle array or string field values
          return Array.isArray(field) ? field[0] : field;
        })
        .filter(Boolean); // Remove any null/undefined values
    }

    return [];
  } catch (error) {
    console.error('Error fetching suggestions:', error);
    throw error;
  }
}

// =============================================================================
// DROPDOWN RENDERING
// =============================================================================

/**
 * Renders suggestions in the dropdown
 * @param {string[]} suggestions - Array of suggestion strings
 * @param {string} userInput - Current user input for highlighting
 */
function renderDropdown(suggestions, userInput) {
  if (suggestions.length === 0) {
    dropdown.innerHTML = '<div class="dropdown-message">No suggestions found</div>';
    dropdown.classList.remove('hidden');
    return;
  }

  currentSuggestions = suggestions;
  activeIndex = -1;

  dropdown.innerHTML = suggestions
    .map((suggestion, index) => {
      const highlighted = highlightSuggestion(suggestion, userInput);
      return `<div class="suggestion-item" data-index="${index}">${highlighted}</div>`;
    })
    .join('');

  dropdown.classList.remove('hidden');
}

/**
 * Shows an error message in the dropdown
 * @param {string} message - Error message to display
 */
function showError(message) {
  dropdown.innerHTML = `<div class="dropdown-message error">${message}</div>`;
  dropdown.classList.remove('hidden');
}

/**
 * Hides the dropdown
 */
function hideDropdown() {
  dropdown.classList.add('hidden');
  dropdown.innerHTML = '';
  currentSuggestions = [];
  activeIndex = -1;
}

// =============================================================================
// KEYBOARD NAVIGATION
// =============================================================================

/**
 * Updates the active suggestion based on keyboard navigation
 * @param {number} newIndex - New active index
 */
function setActiveIndex(newIndex) {
  const items = dropdown.querySelectorAll('.suggestion-item');

  // Remove active class from all items
  items.forEach(item => item.classList.remove('active'));

  // Update active index
  activeIndex = newIndex;

  // Add active class to new item
  if (activeIndex >= 0 && activeIndex < items.length) {
    items[activeIndex].classList.add('active');
    items[activeIndex].scrollIntoView({ block: 'nearest', behavior: 'smooth' });
  }
}

// =============================================================================
// SELECTION HANDLING
// =============================================================================

/**
 * Opens the Avantor SERP in an external window
 * @param {string} searchTerm - The search term to query
 */
function openSearchResults(searchTerm) {
  const width = 1188;  // 32% wider than original 900 (1080 + 10%)
  const height = 900;
  const left = window.screen.width - width - 20;
  const top = 100;

  const windowRef = window.open(
    `${CONFIG.AVANTOR_SERP}${encodeURIComponent(searchTerm)}`,
    CONFIG.WINDOW_NAME,
    `width=${width},height=${height},left=${left},top=${top},resizable=yes,scrollbars=yes`
  );

  // Attempt to resize if window already existed
  if (windowRef) {
    windowRef.resizeTo(width, height);
    windowRef.moveTo(left, top);
  }
}

/**
 * Handles selection of a suggestion
 * @param {string} suggestion - The selected suggestion text
 */
function selectSuggestion(suggestion) {
  searchInput.value = suggestion;
  hideDropdown();
  openSearchResults(suggestion);
}

// =============================================================================
// EVENT HANDLERS
// =============================================================================

/**
 * Handles input events with debouncing
 */
function handleInput() {
  const query = searchInput.value.trim();

  // Clear existing timeout
  if (debounceTimeout) {
    clearTimeout(debounceTimeout);
  }

  // Hide dropdown if query is too short
  if (query.length < CONFIG.MIN_CHARS) {
    hideDropdown();
    return;
  }

  // Debounce the search
  debounceTimeout = setTimeout(async () => {
    try {
      const suggestions = await fetchSuggestions(query);
      renderDropdown(suggestions, query);
    } catch (error) {
      showError('Unable to load suggestions');
    }
  }, CONFIG.DEBOUNCE_MS);
}

/**
 * Handles keyboard navigation
 * @param {KeyboardEvent} event - The keyboard event
 */
function handleKeydown(event) {
  // Only handle keys when dropdown is visible
  if (dropdown.classList.contains('hidden')) {
    return;
  }

  switch (event.key) {
    case 'ArrowDown':
      event.preventDefault();
      if (activeIndex < currentSuggestions.length - 1) {
        setActiveIndex(activeIndex + 1);
      }
      break;

    case 'ArrowUp':
      event.preventDefault();
      if (activeIndex > 0) {
        setActiveIndex(activeIndex - 1);
      }
      break;

    case 'Enter':
      event.preventDefault();
      if (activeIndex >= 0 && activeIndex < currentSuggestions.length) {
        selectSuggestion(currentSuggestions[activeIndex]);
      } else if (searchInput.value.trim()) {
        // If no suggestion selected, use the typed query
        selectSuggestion(searchInput.value.trim());
      }
      break;

    case 'Escape':
      hideDropdown();
      break;
  }
}

/**
 * Handles clicks on suggestion items
 * @param {MouseEvent} event - The click event
 */
function handleDropdownClick(event) {
  const item = event.target.closest('.suggestion-item');
  if (item) {
    const index = parseInt(item.dataset.index, 10);
    if (index >= 0 && index < currentSuggestions.length) {
      selectSuggestion(currentSuggestions[index]);
    }
  }
}

/**
 * Handles clicks outside the search area to close dropdown
 * @param {MouseEvent} event - The click event
 */
function handleClickOutside(event) {
  if (!searchInput.contains(event.target) && !dropdown.contains(event.target)) {
    hideDropdown();
  }
}

// =============================================================================
// INITIALIZATION
// =============================================================================

function init() {
  // Attach event listeners
  searchInput.addEventListener('input', handleInput);
  searchInput.addEventListener('keydown', handleKeydown);
  dropdown.addEventListener('click', handleDropdownClick);
  document.addEventListener('click', handleClickOutside);

  // Focus the search input on page load
  searchInput.focus();
}

// Start the application
init();
