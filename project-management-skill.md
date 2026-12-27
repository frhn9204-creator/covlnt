# Project Management Skill for OpenClaw

This skill implements project organization functionality using OpenClaw's existing group system to create project folders and organize sessions.

## Overview

OpenClaw doesn't have native project support, but it has a robust group system that can be used to simulate project organization. This skill creates a bridge between the user's mental model of "projects" and OpenClaw's "groups".

## Features

- **Create Projects**: Create new project groups
- **Assign Sessions to Projects**: Move sessions between project groups
- **List Projects**: View all available projects
- **Project Management**: Basic project operations like renaming and deleting

## Implementation

### Project Schema

```json
{
  "projects": {
    "projectId": {
      "name": "Project Display Name",
      "description": "Optional project description",
      "createdAt": "timestamp",
      "updatedAt": "timestamp",
      "sessionCount": 0
    }
  }
}
```

### Usage

1. **Create a Project**: Creates a new group in OpenClaw
2. **Assign Session to Project**: Moves a session to a specific group
3. **List Projects**: Shows all project groups and their session counts
4. **Delete Project**: Removes a project group (sessions become ungrouped)

## Integration

This skill integrates with OpenClaw's existing session management tools:
- `sessions` tool for group operations
- `sessions_list` for session discovery
- `progress_card` for tracking project setup progress

## Example Workflow

```
1. User: "Create a project called 'Web Development'"
2. Skill: Creates group "Web Development", tracks in project schema
3. User: "Move my React session to Web Development project"
4. Skill: Uses sessions.patch to assign session to group
```

## Benefits

- Uses existing OpenClaw functionality
- No configuration changes needed
- Familiar folder-like interface
- Session organization persists across sessions