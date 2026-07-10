def run_trigger(trigger_cls):
    
    def _run():
        
        trigger_cls()()
        
    return _run
