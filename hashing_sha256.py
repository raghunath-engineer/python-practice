import hashlib

# Get text from the user
text = input("Enter your text: ")

# Convert text into bytes
data = text.encode("utf-8")

# Generate SHA-256 hash
hash_object = hashlib.sha256(data)

# Convert hash into hexadecimal
hash_value = hash_object.hexdigest()

# Display results
print("\nOriginal text:", text)
print("SHA-256 Hash:", hash_value)
print("Hash length:", len(hash_value))
