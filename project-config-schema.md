# Project Configuration Schema for OpenClaw

## Configuration Overview
This document outlines the project configuration schema for organizing OpenClaw sessions into projects, similar to ChatGPT/Claude/Codex projects.

## Phase 1: Project Configuration Schema

### 1.1 Session Project Assignment
```json
{
  "tools": {
    "sessions": {
      "projectId": {
        "type": "string",
        "description": "Assign session to a specific project",
        "required": false,
        "pattern": "^[a-zA-Z0-9_-]+$",
        "maxLength": 50
      },
      "projectContext": {
        "type": "boolean",
        "description": "Enable project context inheritance for spawned sessions",
        "required": false,
        "default": true
      }
    }
  }
}
```

### 1.2 Project Management Configuration
```json
{
  "tools": {
    "projects": {
      "enabled": {
        "type": "boolean",
        "description": "Enable project organization feature",
        "required": false,
        "default": true
      },
      "maxProjects": {
        "type": "integer",
        "description": "Maximum number of projects per user",
        "required": false,
        "default": 50,
        "minimum": 1,
        "maximum": 200
      },
      "maxSessionsPerProject": {
        "type": "integer", 
        "description": "Maximum number of sessions per project",
        "required": false,
        "default": 100,
        "minimum": 1,
        "maximum": 500
      },
      "defaultProject": {
        "type": "string",
        "description": "Default project for new sessions",
        "required": false
      },
      "projectTemplates": {
        "type": "object",
        "description": "Pre-configured project templates",
        "required": false,
        "patternProperties": {
          "^[a-zA-Z0-9_-]+$": {
            "type": "object",
            "properties": {
              "name": {"type": "string"},
              "description": {"type": "string"},
              "color": {"type": "string", "pattern": "^#[0-9A-Fa-f]{6}$"},
              "icon": {"type": "string"},
              "defaultWorkspace": {"type": "string"},
              "defaultModel": {"type": "string"},
              "allowedModels": {"type": "array", "items": {"type": "string"}}
            },
            "required": ["name", "description"]
          }
        }
      }
    }
  }
}
```

## Phase 2: Session Management Updates

### 2.1 Session Spawn API Updates
```json
{
  "sessions_spawn": {
    "projectId": {
      "type": "string",
      "description": "Assign session to a specific project",
      "required": false
    },
    "projectContext": {
      "type": "boolean", 
      "description": "Enable project context inheritance",
      "required": false,
      "default": true
    }
  }
}
```

### 2.2 Session Metadata Updates
```json
{
  "sessions": [
    {
      "key": "agent:main:dashboard:...",
      "projectId": "web-development",
      "projectName": "Web Development",
      "projectColor": "#3b82f6",
      "projectIcon": "🌐",
      "isProjectDefault": false,
      "projectCreatedAt": "2026-10-18T19:30:00Z",
      "projectUpdatedAt": "2026-10-18T19:30:00Z",
      ...
    }
  ]
}
```

## Phase 3: Project Management API

### 3.1 Project Management Endpoints
```json
{
  "projects": {
    "create": {
      "method": "POST",
      "path": "/api/projects",
      "description": "Create a new project",
      "parameters": {
        "name": {"type": "string", "required": true},
        "description": {"type": "string", "required": true},
        "color": {"type": "string", "pattern": "^#[0-9A-Fa-f]{6}$", "required": false},
        "icon": {"type": "string", "required": false},
        "workspace": {"type": "string", "required": false},
        "template": {"type": "string", "required": false}
      }
    },
    "list": {
      "method": "GET",
      "path": "/api/projects",
      "description": "List all projects for the user",
      "parameters": {
        "limit": {"type": "integer", "default": 50},
        "offset": {"type": "integer", "default": 0},
        "search": {"type": "string", "required": false}
      }
    },
    "get": {
      "method": "GET",
      "path": "/api/projects/{projectId}",
      "description": "Get project details",
      "parameters": {
        "projectId": {"type": "string", "required": true}
      }
    },
    "update": {
      "method": "PUT",
      "path": "/api/projects/{projectId}",
      "description": "Update project details",
      "parameters": {
        "projectId": {"type": "string", "required": true},
        "name": {"type": "string", "required": false},
        "description": {"type": "string", "required": false},
        "color": {"type": "string", "pattern": "^#[0-9A-Fa-f]{6}$", "required": false},
        "icon": {"type": "string", "required": false}
      }
    },
    "delete": {
      "method": "DELETE",
      "path": "/api/projects/{projectId}",
      "description": "Delete a project",
      "parameters": {
        "projectId": {"type": "string", "required": true},
        "migrateSessions": {"type": "boolean", "default": true}
      }
    }
  }
}
```

### 3.2 Session Assignment API
```json
{
  "sessions": {
    "assign": {
      "method": "POST",
      "path": "/api/sessions/{sessionId}/assign",
      "description": "Assign session to a project",
      "parameters": {
        "sessionId": {"type": "string", "required": true},
        "projectId": {"type": "string", "required": true}
      }
    },
    "unassign": {
      "method": "DELETE",
      "path": "/api/sessions/{sessionId}/assign",
      "description": "Remove session from project",
      "parameters": {
        "sessionId": {"type": "string", "required": true}
      }
    },
    "listByProject": {
      "method": "GET",
      "path": "/api/projects/{projectId}/sessions",
      "description": "List sessions in a project",
      "parameters": {
        "projectId": {"type": "string", "required": true},
        "limit": {"type": "integer", "default": 50},
        "offset": {"type": "integer", "default": 0}
      }
    }
  }
}
```

## Phase 4: UI/UX Enhancements

### 4.1 Project Sidebar Structure
```json
{
  "sidebar": {
    "projects": {
      "type": "navigation",
      "sections": [
        {
          "id": "active-projects",
          "title": "Active Projects",
          "items": [
            {
              "id": "project-123",
              "name": "Web Development",
              "color": "#3b82f6",
              "icon": "🌐",
              "sessionCount": 5,
              "isActive": true
            }
          ]
        },
        {
          "id": "templates",
          "title": "Project Templates",
          "items": [
            {
              "id": "template-react",
              "name": "React App",
              "description": "React TypeScript application",
              "icon": "⚛️"
            }
          ]
        }
      ]
    }
  }
}
```

### 4.2 Session List UI Updates
```json
{
  "session-list": {
    "columns": [
      {
        "id": "project",
        "title": "Project",
        "type": "badge",
        "width": "120px",
        "sortable": true,
        "filterable": true
      },
      {
        "id": "project-color",
        "title": "Project Color",
        "type": "color-indicator",
        "width": "40px"
      }
    ],
    "filters": [
      {
        "id": "project",
        "type": "select",
        "label": "Project",
        "options": [
          {"value": "all", "label": "All Projects"},
          {"value": "web-development", "label": "Web Development"},
          {"value": "mobile-app", "label": "Mobile App"}
        ]
      }
    ]
  }
}
```

## Implementation Notes

1. **Backward Compatibility**: All existing sessions will work without projects
2. **Migration**: Existing sessions can be migrated to projects manually
3. **Performance**: Project filtering should be efficient even with large numbers of sessions
4. **Security**: Project access should respect session visibility settings
5. **Collaboration**: Future feature for sharing projects with other users

## Next Steps

1. Implement configuration schema changes
2. Update session spawning logic
3. Add project management API endpoints
4. Update session listing and filtering
5. Implement project sidebar UI
6. Add project templates functionality