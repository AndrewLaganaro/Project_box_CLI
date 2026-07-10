class Pull:
    
    Trigger_class = None
    
    def __call__(self):
        
        if self.Trigger_class is None:
            
            raise RuntimeError("Trigger_class not set.")
        
        self.Trigger_class().run()
