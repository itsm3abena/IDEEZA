import random
from datetime import timedelta

from django.core.management.base import BaseCommand
from django.contrib.auth import get_user_model
from django.utils import timezone

from blog.models import Country, Blog, BlogView


User = get_user_model()


class Command(BaseCommand):
    help = "Seed fake Countries, Blogs and BlogViews for analytics testing."

    def add_arguments(self, parser):
        parser.add_argument(
            "--users",
            type=int,
            default=3,
            help="Ensure at least this many users exist (default: 3)",
        )
        parser.add_argument(
            "--blogs-per-user",
            type=int,
            default=5,
            help="Number of blogs per user (default: 5)",
        )
        parser.add_argument(
            "--views-per-blog-min",
            type=int,
            default=0,
            help="Minimum views per blog (default: 10)",
        )
        parser.add_argument(
            "--views-per-blog-max",
            type=int,
            default=15,
            help="Maximum views per blog (default: 50)",
        )

    def handle(self, *args, **options):
        num_users = options["users"]
        blogs_per_user = options["blogs_per_user"]
        v_min = options["views_per_blog_min"]
        v_max = options["views_per_blog_max"]

        self.stdout.write(self.style.NOTICE("Seeding fake data for analytics..."))

        countries = self._ensure_countries()

        users = self._ensure_users(num_users, countries)

        blogs = self._create_blogs(users, countries, blogs_per_user)

        self._create_views(blogs, users, countries, v_min, v_max)

        self.stdout.write(self.style.SUCCESS("Done. Fake data created."))

    def _ensure_countries(self):
        country_data = [
            ("US", "United States"),
            ("GB", "United Kingdom"),
            ("DE", "Germany"),
            ("IN", "India"),
            ("ET", "Ethiopia"),
        ]

        countries = []
        for code, name in country_data:
            country, created = Country.objects.get_or_create(
                code=code, 
                defaults={
                    "name": name
                }
            )
            
            if created:
                self.stdout.write(f"Created country {code}")
            
            countries.append(country)

        return countries

    def _ensure_users(self, n, countries):

        users = list(User.objects.all())
        existing_count = len(users)

        if existing_count >= n:
            self.stdout.write(
                self.style.NOTICE(
                    f"Found {existing_count} existing users (>= {n}), using them."
                )
            )
            return users

        to_create = n - existing_count
        self.stdout.write(
            self.style.NOTICE(
                f"Found {existing_count} existing users, creating {to_create} more test users."
            )
        )

        start_index = existing_count + 1
        for i in range(start_index, start_index + to_create):
            username = f"testuser{i}"
            country = random.choice(countries)
            
            user = User.objects.create_user(
                username=username,
                email=f"{username}@example.com",
                password="password123",
            )

            users.append(user)
            self.stdout.write(f"Created user {username}")

        return users

    def _create_blogs(self, users, countries, blogs_per_user):
        blogs = []

        now = timezone.now()

        for user in users:
            for i in range(blogs_per_user):

                created_at = now - timedelta(days=random.randint(0, 90))
                country = random.choice(countries)

                blog = Blog.objects.create(
                    author=user,
                    country=country,
                    title=f"Blog by {user.username} #{i+1}",
                    created_at=created_at,
                    is_published=random.choice([True, True, True, False]),
                )

                blogs.append(blog)
                self.stdout.write(f"Created blog {blog.id} for {user.username}")

        return blogs

    def _create_views(self, blogs, users, countries, v_min, v_max):
        if not blogs:
            self.stdout.write(self.style.WARNING("No blogs found, skipping views."))
            return

        now = timezone.now()
        total_views = 0

        for blog in blogs:
            num_views = random.randint(v_min, v_max)
            for _ in range(num_views):
                viewer = random.choice(users + [None])
                country = random.choice(countries + [None])

                viewed_at = now - timedelta(
                    days=random.randint(0, 60),
                    hours=random.randint(0, 23),
                    minutes=random.randint(0, 59),
                )

                BlogView.objects.create(
                    blog=blog,
                    viewer=viewer,
                    country=country,
                    viewed_at=viewed_at,
                )
                total_views += 1

        self.stdout.write(self.style.NOTICE(f"Created {total_views} BlogView rows."))
