
def find_segment_role(movement_dict, segment_name):
  found_roles = set()

  for _, tuple_list in movement_dict.items():
    for segment, role in tuple_list:
      if segment == segment_name:
        found_roles.add(role)
        # If we find more than 1 unique role for this segment, warn the user
        if len(found_roles) > 1:
          print(" Warning: Multiple conflicting roles found for the segment, please specify on your own.")
          return None

  if not found_roles:
    print(f"Segment '{segment_name}' was not found in the movement dictionary.")
    return None

  # Return the role (or one of the roles if a conflict occurred)
  return list(found_roles)[0]


