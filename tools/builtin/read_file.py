from pydantic import BaseModel, Field
from ..base import Tool, ToolInvocation, ToolKind, ToolResult
from utils.path import is_binary_file, resolve_path
from utils.text import count_tokens
from utils.text import truncate_text


class ReadFileParams(BaseModel):
    path: str = Field(..., description="The path of the file to read relative to the current working directory or absolute path.")

    offset: int = Field(1, ge=1 , description="Line number to start reading from, default is 1 (the first line).")
    limit:int | None = Field(None, ge=1 , description="Maximum number of lines to read, default is None (read all lines).")


class ReadFileTool(Tool):
    name = 'read_file'
    description = ('Read a file from the filesystem and return its content. The path can be relative to the current working directory or an absolute path. You can specify an offset to start reading from a specific line and a limit to restrict the number of lines read. cannot read binary files , executable files , etc')

    kind = ToolKind.READ
    schema= ReadFileParams
    MAX_FILE_SIZE = 10 * 1024 * 1024  # 10 MB
    MAX_OUTPUT_TOKENS = 25000
    async def execute(self, invocations: ToolInvocation) -> ToolResult:
        params = ReadFileParams(**invocations.params)
        path = resolve_path(invocations.cwd, params.path)

        if not path.exists():
            return ToolResult.error_result(f"File not found: {path}")
        
        if not path.is_file():
            return ToolResult.error_result(f"Path is not a file: {path}")
        file_size = path.stat().st_size
        if file_size > self.MAX_FILE_SIZE:
            return ToolResult.error_result(f"File is too large to read: {path} ({file_size/(1024*1024):.2f} MB), max allowed is {self.MAX_FILE_SIZE/(1024*1024)} MB)")
        
        if is_binary_file(path):
            file_size_mb = file_size / (1024 * 1024)
            size_str = (
                f"{file_size_mb:.2f} MB"
                if file_size_mb >= 1
                else f"{file_size / 1024:.2f} KB"
            )
            return ToolResult.error_result(
                f"Cannot read binary file: {path} (size: {size_str})"
                f'This tool is designed to read text files only. Please provide a valid text file path.'
            )
        try:
            try:
                content = path.read_text(encoding='utf-8')
            except UnicodeDecodeError:
                content = path.read_text(encoding='latin-1')
            
            lines = content.splitlines()
            total_lines = len(lines)

            if total_lines == 0:
                return ToolResult.success_result(
                    f"File is empty: {path}",
                    metadata={"Lines": 0}
                )
            
            start_idx = max(0, params.offset - 1)

            if params.limit is not None:
                end_idx = min(start_idx + params.limit, total_lines)
            else:
                end_idx = total_lines
            
            selected_lines = lines[start_idx:end_idx]
            formated_lines = []

            for i , line in enumerate(selected_lines, start=start_idx + 1):
                formated_lines.append(f"{i:6}: {line}")

            output = "\n".join(formated_lines)
            token_count = count_tokens(output)

            truncated = False
            if token_count > self.MAX_OUTPUT_TOKENS:
                output = truncate_text(
                    output,
                    self.MAX_OUTPUT_TOKENS,
                    suffix= f'\n... [truncated {total_lines} total lines]'
                )
                truncated = True

            metadata_lines = []
            if start_idx > 0 or end_idx  < total_lines:
                metadata_lines.append(
                    f"Showing lines {start_idx + 1}-{end_idx} of {total_lines} total lines"
                )
            
            if metadata_lines:
                header = " | ".join(metadata_lines) + "\n\n"
                output = header + output
            
            return ToolResult.success_result(
                output=output,
                truncated=truncated,
                metadata={
                    'path': str(path),
                    'total_lines': total_lines,
                    'start_line': start_idx + 1,
                    'end_line': end_idx
                }
            )
        
        except Exception as e:
            return ToolResult.error_result(f"Error reading file: {str(e)}")



        

        

        

        
        

    
