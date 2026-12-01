class Observer:
    def update(self, event_name, data=None):
        pass

class Observable:
    def __init__(self):
        self._observers = []

    def add_observer(self, observer: Observer):
        if observer not in self._observers:
            self._observers.append(observer)

    def remove_observer(self, observer: Observer):
        if observer in self._observers:
            self._observers.remove(observer)

    def notify_observers(self, event_name, data=None):
        for observer in list(self._observers):
            observer.update(event_name, data)
