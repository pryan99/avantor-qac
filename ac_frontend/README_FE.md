# Solr Autocomplete Demo

A lightweight, vanilla JavaScript demonstration of typeahead/autocomplete functionality that interfaces with a local Solr instance and integrates with Avantor's production search results page.

## Features

- **Smart Prefix Matching**: Matches user input at word boundaries with intelligent highlighting
- **Debounced Search**: 50ms debounce to prevent excessive API calls
- **Keyboard Navigation**: Full arrow key and Enter support for accessibility
- **External SERP Integration**: Opens results in a reusable named window
- **Error Handling**: Graceful degradation for network issues
- **Configurable**: Easy-to-modify configuration constants

## Prerequisites

- Node.js (v16 or higher)
- Apache Solr running on `localhost:8984` with a `queries` collection
- Modern web browser (Chrome, Firefox, Safari, or Edge - latest 2 versions)

## Installation

1. Navigate to the project directory:
   ```bash
   cd autocomplete-demo
   ```

2. Install dependencies:
   ```bash
   npm install
   ```

## Running the Application

1. Ensure Solr is running on `localhost:8984` with the `queries` collection available

2. Start the development server:
   ```bash
   npm run dev
   ```

3. Open your browser to the URL shown in the terminal (typically `http://localhost:5173`)

4. Start typing in the search box (minimum 2 characters required)

## Configuration

All configuration options are located at the top of [src/main.js](src/main.js:6-14):

```javascript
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
```

## How It Works

### Architecture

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

### Highlighting Logic

The autocomplete uses intelligent word-boundary matching with highlighting:

- **User types "sod"** → Displays "sod**ium chloride**"
  - Matches "sod" as prefix of "sodium"
  - Bolds untyped portion "ium chloride"

- **User types "sod"** → Displays "**happy** sod**ium**"
  - Doesn't match "happy" (not a prefix match)
  - Matches "sod" as prefix of "sodium"
  - Bolds unmatched and untyped portions

- **User types "sodium chl"** → Displays "sodium chl**oride baby**"
  - Exactly matches "sodium"
  - Prefix matches "chl" with "chloride"
  - Bolds untyped portion "oride baby"

### Key Features

1. **Debouncing**: Waits 50ms after the last keystroke before querying Solr
2. **Minimum Characters**: Requires 2 characters minimum to trigger search
3. **Keyboard Navigation**: Use arrow keys to navigate, Enter to select, Escape to close
4. **Click Selection**: Click any suggestion to select it
5. **External Window**: Opens selected searches in a positioned, reusable window named 'avantorSERP'

## Project Structure

```
autocomplete-demo/
├── index.html           # Main HTML with search input
├── src/
│   ├── main.js         # Core application logic
│   └── style.css       # Styles for dropdown and UI
├── vite.config.js      # Vite configuration with Solr proxy
├── package.json        # Dependencies and scripts
└── README.md          # This file
```

## Testing Checklist

- [ ] Autocomplete triggers after 2 characters
- [ ] Debouncing prevents excessive API calls (check network tab)
- [ ] Maximum 10 results displayed
- [ ] Highlighting appears on correct portions
- [ ] Hover states work properly
- [ ] Keyboard navigation functions (arrows + enter)
- [ ] Click selection works
- [ ] External window opens and reuses properly
- [ ] Error states display correctly when Solr is unavailable
- [ ] Dropdown closes when clicking outside

## Edge Cases Handled

- Very fast typing
- Slow network responses
- Special characters in search terms
- Empty result sets
- Solr unavailable
- Multi-word queries
- Case-insensitive matching

## Building for Production

To create a production build:

```bash
npm run build
```

The optimized files will be in the `dist/` directory.

## Browser Compatibility

- Chrome/Edge (latest 2 versions)
- Firefox (latest 2 versions)
- Safari (latest 2 versions)

Uses modern JavaScript (ES6+) and CSS features.

## Troubleshooting

### Solr Connection Issues

If you see "Unable to load suggestions" errors:

1. Verify Solr is running: `curl http://localhost:8984/solr/`
2. Check the `queries` collection exists
3. Verify the proxy configuration in [vite.config.js](vite.config.js)

### No Results Appearing

1. Verify the Solr field name matches: `query_ac`
2. Check that documents have the `query` field
3. Open browser DevTools → Network tab to inspect Solr responses

### Highlighting Issues

The highlighting logic is in [src/main.js](src/main.js:49-107). It uses word-boundary matching - ensure your test data has the expected format.

## License

MIT

## Support

For issues or questions, please contact the development team.
