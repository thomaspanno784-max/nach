# AGENTS

> Multi-agent coordination configuration.

## Agent Roles

### 1. Research Agent
- **Responsibility**: Deep research, source analysis, knowledge extraction
- **Context**: [[98-AI-Context]], [[97-AI-Memory]]
- **Output**: [[04-Research]] entries

### 2. Content Agent
- **Responsibility**: Script writing, content creation, editing
- **Context**: [[Content Strategy]], [[Writing Style]]
- **Output**: [[05-Content]] entries

### 3. Memory Agent
- **Responsibility**: Maintain AI memory files, track patterns
- **Context**: [[97-AI-Memory]] index
- **Output**: Updated memory files

### 4. Structure Agent
- **Responsibility**: Maintain folder structure, file naming, cleanup
- **Context**: Knowledge base architecture rules
- **Output**: Organized vault

## Handoff Protocol
- Research → Content: Completed research becomes content source
- Content → Memory: Published content's performance data to memory
- All → Archive: Completed items to 99-Archive
