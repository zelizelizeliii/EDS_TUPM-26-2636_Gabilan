"""Flask-WTF forms (Activity 10: RegisterForm, LoginForm, ProfileForm), used unchanged by the acoustic dashboard app."""
from flask_wtf import FlaskForm
from flask_wtf.file import FileField, FileAllowed
from wtforms import StringField, PasswordField, SubmitField
from wtforms.validators import InputRequired, Email, Length


class RegisterForm(FlaskForm):
    email = StringField("Email", validators=[InputRequired(), Email(), Length(max=150)])
    password = PasswordField("Password", validators=[InputRequired(), Length(min=8, message="Use at least 8 characters.")])
    submit = SubmitField("Register")


class LoginForm(FlaskForm):
    email = StringField("Email", validators=[InputRequired(), Email()])
    password = PasswordField("Password", validators=[InputRequired()])
    submit = SubmitField("Login")


class ProfileForm(FlaskForm):
    display_name = StringField("Display Name", validators=[InputRequired(), Length(max=100)])
    picture = FileField("Profile Picture",
                        validators=[FileAllowed(["jpg", "jpeg", "png"], "Only .jpg, .jpeg and .png images are allowed.")])
    submit = SubmitField("Save Profile")
