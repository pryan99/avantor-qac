# Solr Autocomplete Demo - Technical Specification

## Project Overview
Build a lightweight frontend demonstration of typeahead/autocomplete functionality that interfaces with a local Solr instance and showcases search suggestions with seamless integration to Avantor's production search results page.

## Architecture

### System Components
```
[Browser - Autocomplete UI]
    ↓ (debounced keystrokes)
[Vite Dev Server]
    ↓ (proxied to avoid CORS)
[Solr Instance - localhost:8984]
    ↓ (JSON response)
[Render Dropdown]
    ↓ (on selection)
[Avantor SERP - External Window]
```

### Technology Stack
- **Frontend Framework**: Vanilla JavaScript (ES6+)
- **Build Tool**: Vite (latest version)
- **Styling**: Plain CSS with modern features
- **Backend**: Apache Solr (existing, running on localhost:8984)
- **Collection Name**: `queries`

## Functional Requirements

### 1. Search Input Behavior
- **Activation Threshold**: Begin autocomplete after 2 characters typed (configurable)
- **Debounce Delay**: 50ms pause after last keystroke before querying (configurable)
- **Result Limit**: Display maximum 10 suggestions (configurable)

### 2. Solr Integration
- **Endpoint**: `http://localhost:8984/solr/queries/select`
- **Query Parameters**: 
  - `q`: The search term with appropriate wildcard/prefix handling
  - `rows`: 10 (maximum results to return)
  - `wt`: json (response format)
- **CORS Handling**: Use Vite's proxy configuration to route requests

### 3. Suggestion Display
- **Highlighting**: Bold the untyped portion of matches
  - Example: User types "sod" → Display "sod**ium chloride**"
  - Handle prefix for 2nd, 3rd+ terms: User types "sod" →  "**happy** sod**ium**"
  - Handle multi-word matches: User types "sodium chl" →  "sodium chl**oride baby**"
- **Interaction**:
  - Hover effect: Shade/highlight suggestion on mouse over
  - Keyboard navigation: Arrow keys to navigate, Enter to select
  - Click to select

### 4. Result Selection
- **Action**: Open Avantor search results in a named external window
- **URL Pattern**: `https://www.avantorsciences.com/us/en/search/{searchTerm}`
- **Window Behavior**:
  - Use named window target: `'avantorSERP'`
  - Reuse same window for subsequent searches
  - Position window for optimal demo viewing (right side of screen)

## Technical Implementation Details

### Project Structure
```
autocomplete-demo/
├── index.html           # Main HTML with search input
├── src/
│   ├── main.js         # Core application logic
│   ├── autocomplete.js # Autocomplete functionality
│   ├── highlighting.js # Text highlighting utilities
│   └── style.css       # Styles for dropdown and UI
├── vite.config.js      # Vite configuration with proxy
├── package.json        # Dependencies and scripts
└── README.md          # Setup and usage instructions
```

### Key Components

#### 1. Vite Configuration (vite.config.js)
```javascript
export default {
  server: {
    proxy: {
      '/solr': {
        target: 'http://localhost:8984',
        changeOrigin: true,
      }
    }
  }
}
```

#### 2. Debounce Implementation
- Use `setTimeout`/`clearTimeout` pattern
- Configurable delay constant at top of file
- Cancel pending requests when new input arrives

#### 3. Highlighting Logic
- Compare typed characters with suggested term
- Find match position (can be mid-word)
- Split suggestion into matched/unmatched portions
- Wrap unmatched portions in `<strong>` tags
- Safely inject HTML (sanitize to prevent XSS)

#### 4. Dropdown Rendering
- Absolutely positioned below search input
- Hide/show based on focus and result availability
- Apply CSS classes for hover states
- Implement keyboard navigation with active state management

#### 5. Window Management
```javascript
function openSearchResults(searchTerm) {
  const width = 900;
  const height = 700;
  const left = window.screen.width - width - 20;
  const top = 100;
  
  window.open(
    `https://www.avantorsciences.com/us/en/search/${encodeURIComponent(searchTerm)}`,
    'avantorSERP',
    `width=${width},height=${height},left=${left},top=${top}`
  );
}
```

## Non-Functional Requirements

### Performance
- Autocomplete response time < 100ms (excluding network)
- Smooth rendering without flicker
- Efficient DOM updates (minimize reflows)

### Browser Compatibility
- Modern browsers only (Chrome, Firefox, Safari, Edge - latest 2 versions)
- ES6+ JavaScript features acceptable
- CSS Grid/Flexbox for layout

### Code Quality
- Clean, readable code with descriptive variable names
- Comment complex logic sections
- Separate concerns (UI, data fetching, rendering)
- Configuration variables at top of files

### User Experience
- Clear visual feedback for all interactions
- Graceful handling of errors (network, no results)
- Accessible (keyboard navigable)
- Responsive to window resizing

## Configuration Options

All configuration should be easily modifiable at the top of `main.js`:

```javascript
const CONFIG = {
  MIN_CHARS: 2,              // Minimum characters before search
  DEBOUNCE_MS: 50,           // Milliseconds to wait after typing
  MAX_RESULTS: 10,           // Maximum suggestions to display
  SOLR_ENDPOINT: '/solr/queries/select',
  AVANTOR_SERP: 'https://www.avantorsciences.com/us/en/search/',
  WINDOW_NAME: 'avantorSERP'
};
```

## Error Handling

1. **Network Errors**: Display "Unable to load suggestions" message
2. **No Results**: Show "No suggestions found" or hide dropdown
3. **Solr Down**: Graceful degradation with error message
4. **Invalid Input**: Sanitize and handle gracefully

## Testing Considerations

### Manual Testing Checklist
- [ ] Autocomplete triggers after 2 characters
- [ ] Debouncing works correctly
- [ ] Maximum 10 results displayed
- [ ] Highlighting appears on correct portions
- [ ] Hover states work properly
- [ ] Keyboard navigation functions
- [ ] Click selection works
- [ ] External window opens and reuses properly
- [ ] Error states display correctly

### Edge Cases to Test
- Very fast typing
- Slow network responses
- Special characters in search terms
- Empty result sets
- Solr unavailable
- Multiple word queries
- Case sensitivity

## Setup Instructions

1. Ensure Solr is running on localhost:8984 with 'queries' collection
2. Create new Vite project: `npm create vite@latest autocomplete-demo --template vanilla`
3. Install dependencies: `cd autocomplete-demo && npm install`
4. Add proxy configuration to vite.config.js
5. Implement components according to specification
6. Run development server: `npm run dev`
7. Open browser to http://localhost:5173

## Future Enhancements (Out of Scope)

- Fuzzy matching configuration
- Multiple field searching
- Analytics/tracking integration
- Search history
- Categorized results
- Rich result previews
- Mobile responsive design

## Success Criteria

The demo is considered complete when:
1. All functional requirements are met
2. The interface is smooth and professional
3. Code is clean and documented
4. Setup instructions work on a fresh environment
5. Demo can be presented to stakeholders without issues

## Notes for Implementation

- Start with basic functionality, then add enhancements
- Test frequently with the actual Solr instance
- Keep the UI simple and focused on demonstrating autocomplete
- Ensure the demo is self-contained and easy to run
- Consider recording a video of the working demo for documentation