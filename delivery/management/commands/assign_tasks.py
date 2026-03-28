from django.core.management.base import BaseCommand
from delivery.models import DeliveryTask, DeliveryAgent
from django.utils import timezone
import random

class Command(BaseCommand):
    help = 'Automatically assigns pending tasks to available agents based on location matching'

    def handle(self, *args, **kwargs):
        self.stdout.write("Running Auto-Assignment...")
        
        # 1. Get all pending tasks
        pending_tasks = DeliveryTask.objects.filter(status='pending')
        
        if not pending_tasks.exists():
            self.stdout.write(self.style.WARNING("No pending tasks found."))
            return

        # 2. Get all available agents
        available_agents = DeliveryAgent.objects.filter(is_available=True, is_profile_complete=True)
        
        if not available_agents.exists():
            self.stdout.write(self.style.ERROR("No available agents found."))
            return

        assigned_count = 0
        
        for task in pending_tasks:
            # Simple Location Matching Logic
            # We check if the agent's location string is contained in the pickup address or vice versa
            # This is a basic approximation for "nearby" without Geocoding API
            
            best_match = None
            
            for agent in available_agents:
                if agent.location and task.pickup_address:
                    # Case-insensitive check
                    if agent.location.lower() in task.pickup_address.lower() or \
                       task.pickup_address.lower() in agent.location.lower():
                        best_match = agent
                        break
            
            # If no location match found, pick a random available agent (Load Balancing fallback)
            if not best_match:
                best_match = random.choice(available_agents)
            
            # Assign the task
            if best_match:
                task.agent = best_match
                task.status = 'assigned'
                task.save()
                assigned_count += 1
                self.stdout.write(self.style.SUCCESS(f"Assigned Task #{task.id} to {best_match.name} ({best_match.location})"))

        self.stdout.write(self.style.SUCCESS(f"Auto-Assignment Complete. Processed {assigned_count} tasks."))
