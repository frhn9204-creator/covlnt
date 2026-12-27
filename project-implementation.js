/**
 * OpenClaw Project Implementation
 * Uses available OpenClaw tools to implement project functionality
 */

const ProjectManager = require('./project-manager');

class OpenClawProjectManager {
  constructor() {
    this.projectManager = new ProjectManager();
  }

  // Create a new project
  async createProject(name, description = "") {
    try {
      // First, create the group in OpenClaw
      await this.createGroupInOpenClaw(name);
      
      // Then create the project in our config
      const result = await this.projectManager.createProject(name, description);
      
      return {
        success: true,
        ...result,
        action: "create_project"
      };
    } catch (error) {
      return {
        success: false,
        error: error.message,
        action: "create_project"
      };
    }
  }

  // Delete a project
  async deleteProject(projectId) {
    try {
      const project = this.projectManager.getProjectByName(projectId);
      if (!project) {
        return {
          success: false,
          error: "Project not found",
          action: "delete_project"
        };
      }

      // Delete the group from OpenClaw
      await this.deleteGroupInOpenClaw(project.groupId);
      
      // Delete from our config
      const result = await this.projectManager.deleteProject(projectId);
      
      return {
        success: true,
        ...result,
        action: "delete_project"
      };
    } catch (error) {
      return {
        success: false,
        error: error.message,
        action: "delete_project"
      };
    }
  }

  // List all projects
  listProjects() {
    const projects = this.projectManager.listProjects();
    return {
      ...projects,
      action: "list_projects"
    };
  }

  // Assign session to project
  async assignSessionToProject(sessionKey, projectName) {
    try {
      const projectId = this.projectManager.getProjectIdFromName(projectName);
      const result = await this.projectManager.assignSessionToProject(sessionKey, projectId);
      
      return {
        success: true,
        ...result,
        action: "assign_session"
      };
    } catch (error) {
      return {
        success: false,
        error: error.message,
        action: "assign_session"
      };
    }
  }

  // Remove session from project
  async removeSessionFromProject(sessionKey) {
    try {
      const result = await this.projectManager.removeSessionFromProject(sessionKey);
      
      return {
        success: true,
        ...result,
        action: "remove_session"
      };
    } catch (error) {
      return {
        success: false,
        error: error.message,
        action: "remove_session"
      };
    }
  }

  // Get sessions in a project
  async getSessionsInProject(projectName) {
    try {
      const projectId = this.projectManager.getProjectIdFromName(projectName);
      const project = this.projectManager.getProjectByName(projectName);
      
      if (!project) {
        return {
          success: false,
          error: "Project not found",
          action: "get_project_sessions"
        };
      }

      // List sessions and filter by group
      const sessions = await this.listSessions();
      const projectSessions = sessions.filter(session => 
        session.group === project.groupId
      );

      return {
        success: true,
        projectId,
        projectName: project.name,
        sessions: projectSessions,
        count: projectSessions.length,
        action: "get_project_sessions"
      };
    } catch (error) {
      return {
        success: false,
        error: error.message,
        action: "get_project_sessions"
      };
    }
  }

  // OpenClaw API methods
  async createGroupInOpenClaw(name) {
    try {
      // Use the sessions tool to create a group
      const result = await tool_call('openclaw:core:sessions', {
        action: 'group_set',
        names: [name]
      });
      
      if (result && result.success) {
        console.log(`Group "${name}" created successfully in OpenClaw`);
        return true;
      } else {
        throw new Error('Failed to create group in OpenClaw');
      }
    } catch (error) {
      console.error('Error creating group in OpenClaw:', error);
      throw error;
    }
  }

  async deleteGroupInOpenClaw(name) {
    try {
      // Use the sessions tool to delete a group
      const result = await tool_call('openclaw:core:sessions', {
        action: 'group_delete',
        name: name
      });
      
      if (result && result.success) {
        console.log(`Group "${name}" deleted successfully from OpenClaw`);
        return true;
      } else {
        throw new Error('Failed to delete group from OpenClaw');
      }
    } catch (error) {
      console.error('Error deleting group from OpenClaw:', error);
      throw error;
    }
  }

  async patchSessionInOpenClaw(sessionKey, patchData) {
    try {
      // Use the sessions tool to patch a session
      const result = await tool_call('openclaw:core:sessions', {
        action: 'patch',
        sessionKey: sessionKey,
        ...patchData
      });
      
      if (result && result.success) {
        console.log(`Session "${sessionKey}" patched successfully in OpenClaw`);
        return true;
      } else {
        throw new Error('Failed to patch session in OpenClaw');
      }
    } catch (error) {
      console.error('Error patching session in OpenClaw:', error);
      throw error;
    }
  }

  async listSessions() {
    try {
      // Use the sessions_list tool to get all sessions
      const result = await tool_call('openclaw:core:sessions_list', {
        includeDerivedTitles: true,
        limit: 100
      });
      
      if (result && result.sessions) {
        return result.sessions;
      } else {
        throw new Error('Failed to list sessions');
      }
    } catch (error) {
      console.error('Error listing sessions:', error);
      throw error;
    }
  }
}

// Export for use
module.exports = OpenClawProjectManager;