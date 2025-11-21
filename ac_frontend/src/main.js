import './style.css'

// =============================================================================
// CONFIGURATION
// =============================================================================
const CONFIG = {
  MIN_CHARS: 2,              // Minimum characters before search triggers
  DEBOUNCE_MS: 50,           // Milliseconds to wait after typing stops
  MAX_RESULTS: 10,           // Maximum suggestions to display
  MIN_COUNT: 100,            // Minimum count threshold for suggestions
  SOLR_ENDPOINT: '/solr/queries/select',
  SOLR_FIELD: 'query_ac',         // Field for word-based autocomplete
  SOLR_EXACT_FIELD: 'query_ac_exact',  // Field for exact match (with hyphens, etc)
  RESPONSE_FIELD: 'query',   // Field containing suggestion text in response
  AVANTOR_SERP: 'https://www.avantorsciences.com/us/en/search/',
  WINDOW_NAME: 'avantorSERP',
  ENABLE_CATEGORIES: true    // Enable category-scoped search refinements
};

// =============================================================================
// STATE
// =============================================================================
let debounceTimeout = null;
let activeIndex = -1;      // Currently selected suggestion via keyboard
let currentSuggestions = []; // Store current suggestions for keyboard nav
let currentItems = [];       // Store all dropdown items (suggestions + category lines)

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
 * @returns {Promise<Array>} Array of suggestion objects with text and optional category data
 */
async function fetchSuggestions(query) {
  try {
    const params = new URLSearchParams({
      q: `${CONFIG.SOLR_EXACT_FIELD}:"${query}" OR ${CONFIG.SOLR_FIELD}:"${query}"`,
      fq: `count:[${CONFIG.MIN_COUNT} TO *]`,
      rows: CONFIG.MAX_RESULTS,
      sort: 'query($exact) desc, count desc',
      exact: `${CONFIG.SOLR_EXACT_FIELD}:"${query}"`,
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
          const text = Array.isArray(field) ? field[0] : field;

          if (!text) return null;

          const suggestion = { text };

          // Extract category data if feature is enabled
          if (CONFIG.ENABLE_CATEGORIES) {
            const categories = [];

            // Check for cat1 data
            if (doc.cat1_label_s && doc.cat1_url_s) {
              categories.push({
                label: Array.isArray(doc.cat1_label_s) ? doc.cat1_label_s[0] : doc.cat1_label_s,
                url: Array.isArray(doc.cat1_url_s) ? doc.cat1_url_s[0] : doc.cat1_url_s
              });
            }

            // Check for cat2 data
            if (doc.cat2_label_s && doc.cat2_url_s) {
              categories.push({
                label: Array.isArray(doc.cat2_label_s) ? doc.cat2_label_s[0] : doc.cat2_label_s,
                url: Array.isArray(doc.cat2_url_s) ? doc.cat2_url_s[0] : doc.cat2_url_s
              });
            }

            if (categories.length > 0) {
              suggestion.categories = categories;
            }
          }

          return suggestion;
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
 * Reorders suggestions to promote the first result with categories to the top
 * @param {Array} suggestions - Array of suggestion objects
 * @returns {Array} Reordered array with first categorized result at position 0
 */
function reorderSuggestions(suggestions) {
  if (!CONFIG.ENABLE_CATEGORIES || suggestions.length === 0) {
    return suggestions;
  }

  // Find the first result with categories
  const firstCategoryIndex = suggestions.findIndex(s => s.categories && s.categories.length > 0);

  // If no categories found, return original order
  if (firstCategoryIndex === -1 || firstCategoryIndex === 0) {
    return suggestions;
  }

  // Move the first categorized result to position 0
  const reordered = [...suggestions];
  const [categorizedItem] = reordered.splice(firstCategoryIndex, 1);
  reordered.unshift(categorizedItem);

  return reordered;
}

/**
 * Renders suggestions in the dropdown
 * @param {Array} suggestions - Array of suggestion objects with text and optional categories
 * @param {string} userInput - Current user input for highlighting
 */
function renderDropdown(suggestions, userInput) {
  if (suggestions.length === 0) {
    dropdown.innerHTML = '<div class="dropdown-message">No suggestions found</div>';
    dropdown.classList.remove('hidden');
    return;
  }

  // Reorder suggestions to promote first result with categories
  const orderedSuggestions = reorderSuggestions(suggestions);

  currentSuggestions = orderedSuggestions;
  currentItems = [];
  activeIndex = -1;

  let html = '';
  let itemIndex = 0;

  orderedSuggestions.forEach((suggestion, suggestionIndex) => {
    const highlighted = highlightSuggestion(suggestion.text, userInput);

    // Main suggestion item
    html += `<div class="suggestion-item" data-item-index="${itemIndex}" data-suggestion-index="${suggestionIndex}">${highlighted}</div>`;
    currentItems.push({
      type: 'suggestion',
      suggestionIndex: suggestionIndex,
      text: suggestion.text
    });
    itemIndex++;

    // Add category lines only for the first result (which now has categories at position 0)
    if (CONFIG.ENABLE_CATEGORIES && suggestionIndex === 0 && suggestion.categories && suggestion.categories.length > 0) {
      suggestion.categories.forEach((category, catIndex) => {
        html += `<div class="category-item" data-item-index="${itemIndex}" data-suggestion-index="${suggestionIndex}" data-category-index="${catIndex}">↳ in ${category.label}</div>`;
        currentItems.push({
          type: 'category',
          suggestionIndex: suggestionIndex,
          categoryIndex: catIndex,
          url: category.url
        });
        itemIndex++;
      });
    }
  });

  dropdown.innerHTML = html;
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
  currentItems = [];
  activeIndex = -1;
}

// =============================================================================
// KEYBOARD NAVIGATION
// =============================================================================

/**
 * Updates the active item based on keyboard navigation
 * @param {number} newIndex - New active index
 */
function setActiveIndex(newIndex) {
  const items = dropdown.querySelectorAll('.suggestion-item, .category-item');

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
 * @param {string} categoryUrl - Optional category-filtered URL (includes query params)
 */
function openSearchResults(searchTerm, categoryUrl = null) {
  const width = 1188;  // 32% wider than original 900 (1080 + 10%)
  const height = 900;
  const left = window.screen.width - width - 20;
  const top = 100;

  // Use category URL if provided, otherwise use simple search URL
  const url = categoryUrl
    ? `${CONFIG.AVANTOR_SERP}${categoryUrl}`
    : `${CONFIG.AVANTOR_SERP}${encodeURIComponent(searchTerm)}`;

  const windowRef = window.open(
    url,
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
 * Handles selection of a suggestion (main item)
 * @param {string} suggestion - The selected suggestion text
 */
function selectSuggestion(suggestion) {
  searchInput.value = suggestion;
  hideDropdown();
  openSearchResults(suggestion);
}

/**
 * Handles selection of a category (filtered search)
 * @param {string} categoryUrl - The category-filtered URL with query params
 */
function selectCategory(categoryUrl) {
  hideDropdown();
  openSearchResults(null, categoryUrl);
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
      if (activeIndex < currentItems.length - 1) {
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
      if (activeIndex >= 0 && activeIndex < currentItems.length) {
        const item = currentItems[activeIndex];
        if (item.type === 'suggestion') {
          selectSuggestion(item.text);
        } else if (item.type === 'category') {
          selectCategory(item.url);
        }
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
 * Handles clicks on dropdown items (suggestions and categories)
 * @param {MouseEvent} event - The click event
 */
function handleDropdownClick(event) {
  const suggestionItem = event.target.closest('.suggestion-item');
  const categoryItem = event.target.closest('.category-item');

  if (suggestionItem) {
    const itemIndex = parseInt(suggestionItem.dataset.itemIndex, 10);
    if (itemIndex >= 0 && itemIndex < currentItems.length) {
      const item = currentItems[itemIndex];
      if (item.type === 'suggestion') {
        selectSuggestion(item.text);
      }
    }
  } else if (categoryItem) {
    const itemIndex = parseInt(categoryItem.dataset.itemIndex, 10);
    if (itemIndex >= 0 && itemIndex < currentItems.length) {
      const item = currentItems[itemIndex];
      if (item.type === 'category') {
        selectCategory(item.url);
      }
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
