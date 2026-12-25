# ./pylon/helper.py
# Pylon helper classes and methods

class CallbackHost:
    def __init__(self, func=None):
        self.func = func

    def call(self, args):
        if self.func is None:
            raise MissingPropertyError()
        try:
            return self.func(args)
        except Exception as error:
            return error

class CallbackList():
    def __init__(self, stack=[]):
        self.__stack = stack
    
    def push(self, callback: CallbackHost):
        try:
            self.__stack.append(callback)
        except OverflowError as e:
            raise RuntimeWarning("Stack Overflow, ArrayList overflowed bounds.") from e

    def pop(self):
        if len(self.__stack) == 0: return
        return self.__stack.pop(0)

    def peek(self):
        if len(self.__stack) == 0: return
        return self.__stack[0]

    def __len__(self):
        return len(self.__stack)

    def run_next(self, args=None):
        if len(self.__stack) == 0: return
        out = None
        try:
            callback = self.pop()
            if not (args is None):
                out = callback(args)
            else:
                out = callback()
        except Exception as error:
            return error
        return out
    
    def run_all(self):
        while self.__stack:
            self.run_next()
    
    def clear_all(self):
        self.__stack = []
        raise RuntimeWarning("Clearing callback stack without calling elements. Type: " + type(self) + "::" + self.__hash__() + ", this is to be avoided.")

class FatalError(RuntimeError):
    """PyLE encountered a fatal issue during runtime and cannot safely continue"""