/**
 * Project Manager for OpenClaw
 * Implements project organization using OpenClaw's group system
 */

const fs = require('fs');
const path = require('path');

class ProjectManager {
  constructor() {
    this.configPath = path.join(__dirname, 'project-config.json');
    this.loadConfig();
  }

  loadConfig() {
    try {
      if (fs.existsSync(this.configPath)) {
        const data = fs.readFileSync(this.configPath, 'utf8');
        this.config = JSON.parse(data);
      } else {
        this.config = {
          projects: {},
          version: "1.0.0",
          lastUpdated: new Date().toISOString()
        };
        this.saveConfig();
      }
    } catch (error) {
      this.config = {
        projects: {},
        version: "1.0.0", 
        lastUpdated: new Date().toISOString()
      };
    }
  }

  saveConfig() {
    this.config.lastUpdated = new Date().toISOString();
    fs.writeFileSync(this.configPath, JSON.stringify(this.config, null, 2));
  }

  // Create a new project
  async createProject(name, description = "") {
    const projectId = this.generateProjectId(name);
    
    if (this.config.projects[projectId]) {
      throw new Error(`Project "${name}" already exists`);
    }

    // Create the group in OpenClaw
    try {
      await this.createGroup(name);
      
      this.config.projects[projectId] = {
        name,
        description,
        createdAt: new Date().toISOString(),
        updatedAt: new Date().toISOString(),
        sessionCount: 0,
        groupId: name // Use the same name for groupId
      };
      
      this.saveConfig();
      return {
        success: true,
        projectId,
        message: `Project "${name}" created successfully`
      };
    } catch (error) {
      throw new Error(`Failed to create project: ${error.message}`);
    }
  }

  // Delete a project
  async deleteProject(projectId) {
    const project = this.config.projects[projectId];
    if (!project) {
      throw new Error(`Project not found`);
    }

    // Remove the group from OpenClaw
    try {
      await this.deleteGroup(project.groupId);
      
      delete this.config.projects[projectId];
      this.saveConfig();
      
      return {
        success: true,
        message: `Project "${project.name}" deleted successfully`
      };
    } catch (error) {
      throw new Error(`Failed to delete project: ${error.message}`);
    }
  }

  // List all projects
  listProjects() {
    const projects = Object.values(this.config.projects);
    return {
      count: projects.length,
      projects: projects.map(p => ({
        id: this.getProjectIdFromName(p.name),
        name: p.name,
        description: p.description,
        sessionCount: p.sessionCount,
        createdAt: p.createdAt,
        updatedAt: p.updatedAt
      }))
    };
  }

  // Get project by name
  getProjectByName(name) {
    const projectId = this.generateProjectId(name);
    return this.config.projects[projectId];
  }

  // Assign session to project
  async assignSessionToProject(sessionKey, projectId) {
    const project = this.config.projects[projectId];
    if (!project) {
      throw new Error(`Project not found`);
    }

    try {
      // Use OpenClaw's sessions.patch to assign session to group
      await this.patchSession(sessionKey, {
        group: project.groupId
      });
      
      // Update session count
      project.sessionCount += 1;
      project.updatedAt = new Date().toISOString();
      this.saveConfig();
      
      return {
        success: true,
        message: `Session assigned to project "${project.name}"`,
        projectId,
        sessionCount: project.sessionCount
      };
    } catch (error) {
      throw new Error(`Failed to assign session to project: ${error.message}`);
    }
  }

  // Remove session from project
  async removeSessionFromProject(sessionKey) {
    try {
      // Find which project the session belongs to
      let foundProject = null;
      for (const [projectId, project] of Object.entries(this.config.projects)) {
        // This would require checking session groups, but for now we'll just remove from group
        await this.patchSession(sessionKey, {
          group: null
        });
        
        // Update session count
        if (project.sessionCount > 0) {
          project.sessionCount -= 1;
          foundProject = projectId;
        }
      }
      
      if (foundProject) {
        this.config.projects[foundProject].updatedAt = new Date().toISOString();
      }
      
      this.saveConfig();
      
      return {
        success: true,
        message: "Session removed from project"
      };
    } catch (error) {
      throw new Error(`Failed to remove session from project: ${error.message}`);
    }
  }

  // Helper methods
  generateProjectId(name) {
    return name.toLowerCase().replace(/[^a-z0-9]/g, '-');
  }

  getProjectIdFromName(name) {
    return this.generateProjectId(name);
  }

  // Mock OpenClaw API calls (would be replaced with actual tool calls)
  async createGroup(name) {
    // This would use the OpenClaw sessions API to create a group
    console.log(`Creating group: ${name}`);
    // In real implementation, this would be:
    // await tool_call('openclaw:core:sessions', { action: 'group_set', names: [name] });
  }

  async deleteGroup(name) {
    // This would use the OpenClaw sessions API to delete a group
    console.log(`Deleting group: ${name}`);
    // In real implementation, this would be:
    // await tool_call('openclaw:core:sessions', { action: 'group_delete', name });
  }

  async patchSession(sessionKey, patchData) {
    // This would use the OpenClaw sessions API to patch a session
    console.log(`Patching session ${sessionKey} with:`, patchData);
    // In real implementation, this would be:
    // await tool_call('openclaw:core:sessions', { 
    //   action: 'patch', 
    //   sessionKey, 
    //   ...patchData 
    // });
  }
}

// Export for use
module.exports = ProjectManager;