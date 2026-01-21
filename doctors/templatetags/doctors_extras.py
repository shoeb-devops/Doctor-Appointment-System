from django import template

register = template.Library()

@register.filter
def split_days(value):
    """
    Splits a string like "0:Mon,1:Tue" into a list of tuples [(0, 'Mon'), (1, 'Tue')]
    """
    if not value:
        return []
    result = []
    days = value.split(',')
    for day in days:
        if ':' in day:
            num, name = day.split(':')
            result.append((int(num), name))
    return result

@register.filter
def is_schedule_day(day_num, schedules):
    """
    Checks if the given day_num is active in the schedules
    """
    if not schedules:
        return False
    
    # Ensure day_num is integer
    try:
        day_num = int(day_num)
    except (ValueError, TypeError):
        return False
        
    for schedule in schedules:
        if schedule.day_of_week == day_num and schedule.is_active:
            return True
    return False
