/**
 * OpenClaw Project Management Complete Demo
 * Demonstrates the full project organization feature implementation
 * Integrates with runtime context information
 */

const OpenClawProjectManager = require('./project-manager-final-complete');

// Create demo instance with requester profile from runtime context
const requesterProfile = {
  id: "gateway-owner",
  display_name: "Zikra Rahman"
};

const projectManager = new OpenClawProjectManager(requesterProfile);

// Demo functions
async function demoProjectManagement() {
  console.log('🚀 OpenClaw Project Management Complete Demo');
  console.log('============================================');
  console.log('Requester:', requesterProfile.display_name);
  console.log('Requester ID:', requesterProfile.id);
  
  try {
    // 1. Create a new project
    console.log('\n1️⃣ Creating a new project...');
    const createResult = await projectManager.createProject('Web Development', 'Frontend and backend web projects');
    console.log('Create Result:', createResult);
    
    if (createResult.success) {
      const projectId = createResult.projectId;
      
      // 2. List all projects
      console.log('\n2️⃣ Listing all projects...');
      const listResult = await projectManager.listProjects();
      console.log('List Result:', listResult);
      
      // 3. Get a specific project
      console.log('\n3️⃣ Getting specific project...');
      const getProjectResult = await projectManager.getProject('Web Development');
      console.log('Get Project Result:', getProjectResult);
      
      // 4. Create another project
      console.log('\n4️⃣ Creating another project...');
      const createResult2 = await projectManager.createProject('Mobile Development', 'iOS and Android mobile apps');
      console.log('Create Result 2:', createResult2);
      
      // 5. List projects again
      console.log('\n5️⃣ Listing projects after creating second one...');
      const listResult2 = await projectManager.listProjects();
      console.log('List Result 2:', listResult2);
      
      // 6. Demonstrate session assignment (mock)
      console.log('\n6️⃣ Demonstrating session assignment...');
      console.log('Note: This would use actual session keys from OpenClaw');
      console.log('Example: projectManager.assignSessionToProject("agent:main:dashboard:xxx", "Web Development")');
      
      // 7. Delete a project
      console.log('\n7️⃣ Deleting a project...');
      const deleteResult = await projectManager.deleteProject(createResult2.projectId);
      console.log('Delete Result:', deleteResult);
      
      // 8. Final list
      console.log('\n8️⃣ Final project list...');
      const listResult3 = await projectManager.listProjects();
      console.log('Final List Result:', listResult3);
      
    } else {
      console.error('Failed to create project:', createResult.error);
    }
    
  } catch (error) {
    console.error('Demo error:', error);
  }
}

// Run the demo
if (require.main === module) {
  demoProjectManagement().catch(console.error);
}

module.exports = { demoProjectManagement, projectManager, requesterProfile };