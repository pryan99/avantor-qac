# AC Category Feature Specification

## Feature Overview
Enhance the autocomplete dropdown to display category-scoped refinements for search suggestions that have associated category data. This provides users with the ability to search within specific product categories directly from the autocomplete interface.

## Dependency
This specification extends the [Autocomplete Demo Specification](./autocomplete-demo-spec.md) and assumes that base implementation is complete and functional.

## Functional Requirements

### 1. Category Data Detection
- **Source Fields**: Check for presence of `cat1_s`, `cat2_s`, `cat1_label_s`, `cat2_label_s`, `cat1_url_s`, `cat2_url_s` in Solr response
- **Maximum Categories**: Support 0, 1, or 2 categories per search term
- **Field Structure**:
  - `catX_s`: Full category data (e.g., "821290:Glove Boxes and Glove Bags:407")
  - `catX_label_s`: Display label (e.g., "Glove Boxes and Glove Bags")
  - `catX_url_s`: URL parameters for filtering (e.g., "nitrile gloves?query=nitrile gloves:relevance:category:821290")

### 2. Result Ordering and Promotion
- **Single Promotion Rule**: 
  - Identify the FIRST result in the response that contains category fields
  - Move this result to the top position in the dropdown
  - Display its categories as sub-items
- **Other Results**: 
  - All other results display normally, even if they have category data
  - Category data is ignored for non-promoted results
- **No Categories Case**: If no results have categories, maintain original order

### 3. Visual Display

#### Category Result Structure
```
[Main suggestion text]
  ↳ in [Category 1 Name]
  ↳ in [Category 2 Name]
[Next regular suggestion]
[Another regular suggestion]
...
```

#### Styling Requirements
- **Main suggestion**: Standard styling as per base spec
- **Category lines**:
  - Indented (approximately 20-30px)
  - Slightly subdued color (e.g., #666 vs #000 for main)
  - Bent arrow icon: Use SVG for better visual consistency
  - Format: `[arrow icon] in {category_label}`
  - Smaller or same font size as main suggestion

### 4. Interaction Behavior

#### Hover State
Each line (main + categories) has independent hover state

#### Click Behavior
- **Main suggestion click** (the term itself): 
  - Uses simple search URL as before
  - Opens: `https://www.avantorsciences.com/us/en/search/{query}`
  - Example: clicking "nitrile gloves" → `https://www.avantorsciences.com/us/en/search/nitrile gloves`
- **Category line click** (indented lines with arrow): 
  - Uses the complex filtered URL from `catX_url_s`
  - Opens: `https://www.avantorsciences.com/us/en/search/{catX_url_s}`
  - Example: clicking "↳ in Gloves" → `https://www.avantorsciences.com/us/en/search/nitrile gloves?query=nitrile gloves:relevance:category:14433167`
- **Each line is independently clickable** with its own destination URL

#### Keyboard Navigation
- Arrow keys navigate through all visible lines (main suggestions + category lines)
- Enter key activates the currently highlighted line
- Category lines are treated as separate selectable items

### 5. Result Count Logic
- **Categories DO NOT count** toward the 10-item limit
- Display up to 10 main suggestions
- Category lines are bonus items that appear below their parent suggestion
- Example: If first result has 2 categories, dropdown shows 10 main items + 2 category lines = 12 total lines
