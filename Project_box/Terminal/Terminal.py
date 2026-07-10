import subprocess


class Terminal:

    @staticmethod
    def run(command, capture_output = True, input = None, use_popen = False, show_output = (False, "Results"), dir = None):
        """
        Executa comandos no terminal.
        """
        
        try:
            
            enabled, mode = show_output
            
            if use_popen or input is not None:
                process = subprocess.Popen( command,
                                            stdin = subprocess.PIPE,
                                            stdout = subprocess.PIPE if capture_output else None,
                                            stderr = subprocess.PIPE if capture_output else None,
                                            text = True,
                                            shell = isinstance(command, str),
                                            cwd = dir
                                                )
                
                stdout, stderr = process.communicate(input=input)
                
                process.stdout_data = stdout
                process.stderr_data = stderr
                
                if enabled:
                    
                    Terminal._print_output(stdout, stderr, mode)
                    
            else:
                
                process = subprocess.run(command,
                                        shell = isinstance(command, str),
                                        capture_output = capture_output,
                                        text = True,
                                        check = False,
                                        cwd = dir
                                            )
                
                if enabled:
                    
                    Terminal._print_output(process.stdout, process.stderr, mode)
                    
            return process
        
        except Exception as e:
            
            print(f"❌ Erro ao executar comando: {e}")
            
            return None
        
        
    @staticmethod
    def _print_output(stdout, stderr, mode):
        
        if mode == "Results" and stdout:
            
            print(stdout.strip())
            
        elif mode == "Error" and stderr:
            
            print(stderr.strip())
            
        elif mode == "Full":
            
            if stdout:
                
                print(stdout.strip())
                
            if stderr:
                
                print(stderr.strip())
