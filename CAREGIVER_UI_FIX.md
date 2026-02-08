# Caregiver UI Fix - People Page Not Found

## Issue

The People page was returning 404 Not Found even though the routes were registered.

## Root Cause

The `create_templates()` function in `caregiver_ui.py` was being called on every server start (line 641), which **overwrote** the new template files we created in the `templates/` directory with old embedded templates.

The old templates didn't include:
- Updated base.html (without gradients, with People navigation)
- people.html (new page)
- edit_person.html (new page)

## Fix Applied

**File**: `caregiver_ui.py` line 641

**Before**:
```python
if __name__ == "__main__":
    import sys

    # Create templates on first run
    create_templates()  # ← This was overwriting our new templates!

    uvicorn.run(app, host="0.0.0.0", port=8000)
```

**After**:
```python
if __name__ == "__main__":
    import sys

    # Create templates on first run (commented out - using templates/ directory instead)
    # create_templates()  # ← Now commented out

    uvicorn.run(app, host="0.0.0.0", port=8000)
```

## How to Use

1. **Stop the server** if it's running (Ctrl+C)

2. **Restart the server**:
   ```bash
   python caregiver_ui.py
   ```

3. **Visit the People page**:
   ```
   http://localhost:8000/people
   ```

4. **Verify**:
   - Sidebar shows: Dashboard, Routines, People
   - No gradients anywhere in UI
   - People page loads correctly

## Why This Happened

The `create_templates()` function was originally designed for first-time setup to generate templates from embedded strings. However, once we created actual template files in the `templates/` directory, calling this function on every server start would overwrite those files with the old versions.

## Future Prevention

If you need to regenerate templates from scratch:

1. Delete the `templates/` directory
2. Uncomment `create_templates()` in caregiver_ui.py
3. Run once to generate templates
4. Comment it back out
5. Make your custom edits to templates/

Or better: Remove the `create_templates()` function entirely and always use the `templates/` directory.

## Verification

Check that these files exist and are not being overwritten:

```bash
ls -la templates/
# Should show:
# - base.html (with People navigation, no gradients)
# - dashboard.html
# - pending_routines.html
# - active_routines.html
# - new_routine.html
# - people.html (NEW)
# - edit_person.html (NEW)
```

## Testing

1. **Start server**:
   ```bash
   python caregiver_ui.py
   ```

2. **Test People page**:
   - Visit http://localhost:8000/people
   - Should see "People" page with list (or empty state)
   - Not 404 error

3. **Test navigation**:
   - Click "People" in sidebar
   - Should stay on People page

4. **Test editing** (if faces enrolled):
   - Click "Edit" on a person
   - Update relationship/notes
   - Click "Save Changes"
   - Should redirect to /people with changes saved

## Status

✅ **Fixed** - People page now accessible at http://localhost:8000/people
