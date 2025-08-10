import React, { useState, useEffect } from "react";
import { useNavigate, Link } from "react-router-dom";
import { useTranslation } from 'react-i18next';
import styles from "../styles/auth.module.css";
import { BACKEND_URL } from "../config";

const Login = () => {
    const [email, setEmail] = useState("");
    const [password, setPassword] = useState("");
    const navigate = useNavigate();
    const { t } = useTranslation();

    useEffect(() => {
        // Définir le titre de la page
        document.title = "Memory Curve";
    }, []);

    const handleSubmit = async (e) => {
        e.preventDefault();
        try {
            const response = await fetch(`${BACKEND_URL}/login`, {
                method: "POST",
                headers: { "Content-Type": "application/json" },
                body: JSON.stringify({ email, password }),
            });

            const data = await response.json();
            if (response.ok) {
                sessionStorage.setItem("user_id", data.user_id);
                navigate("/main");
            } else {
                alert(data.detail);
            }
        } catch (error) {
            console.error("Error during login:", error);
            alert(t('login.errors.generic'));
        }
    };

    const handleGoogleLogin = async () => {
        try {
            const response = await fetch(`${BACKEND_URL}/auth/google`);
            const data = await response.json();
            if (data.url) {
                window.location.href = data.url;
            } else {
                alert(t('login.errors.googleAuth'));
            }
        } catch (error) {
            console.error("Error initiating Google login:", error);
            alert(t('login.errors.generic'));
        }
    };

    return (
        <div className={styles.authContainer}>
            <Link to="/" className={styles.backButton}>{t('login.backButton')}</Link>
            <h1>{t('login.title')}</h1>
            <form onSubmit={handleSubmit}>
                <div className={styles.formGroup}>
                    <label>{t('login.form.email.label')}</label>
                    <input type="email" value={email} onChange={(e) => setEmail(e.target.value)} required />
                </div>
                <div className={styles.formGroup}>
                    <label>{t('login.form.password.label')}</label>
                    <input type="password" value={password} onChange={(e) => setPassword(e.target.value)} required />
                </div>
                <button type="submit" className={styles.submitButton}>{t('login.form.submit')}</button>
            </form>

            <div className={styles.divider}>
                <hr />
                <span>{t('login.divider')}</span>
                <hr />
            </div>

            <div className={styles.googleLogin}>
                <button onClick={handleGoogleLogin} className={styles.googleBtn}>
                    <img src="/g-logo.png" alt={t('login.google.logo.alt')} className={styles.googleIcon} />
                    <span>{t('login.google.button')}</span>
                </button>
            </div>

            <p className={styles.authSwitch}>
                {t('login.register.text')} <Link to="/register">{t('login.register.link')}</Link>
            </p>
        </div>
    );
};

export default Login;
